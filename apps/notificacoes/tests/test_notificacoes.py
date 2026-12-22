from django.test import TestCase

from apps.financeiro.helpers.mes import formatar_mes, mes_atual
from apps.financeiro.tests.apoio import API, cliente_autenticado, criar_categoria, criar_despesa
from apps.notificacoes.models import Notificacao

URL = f"{API}/notificacoes/"
URL_AMIGOS = f"{API}/amigos/"


def tornar_amigos(ana, bia, email_bia="bia@exemplo.com"):
    ana.post(f"{URL_AMIGOS}convites/", {"email": email_bia}, format="json")
    convite = bia.get(URL_AMIGOS).data["convites_recebidos"][0]["id"]
    bia.post(f"{URL_AMIGOS}convites/{convite}/aceitar/")
    return ana.get(URL_AMIGOS).data["amigos"][0]["id"], bia.get(URL_AMIGOS).data["amigos"][0]["id"]


class TesteNotificacoesDeAmizade(TestCase):
    def setUp(self):
        self.ana = cliente_autenticado("ana@exemplo.com", nome="Ana")
        self.bia = cliente_autenticado("bia@exemplo.com", nome="Bia")

    def test_convite_notifica_quem_recebe(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        resposta = self.bia.get(URL)
        self.assertEqual(resposta.data["nao_lidas"], 1)
        self.assertEqual(resposta.data["notificacoes"][0]["tipo"], "convite_amizade")
        self.assertIn("Ana", resposta.data["notificacoes"][0]["mensagem"])
        self.assertEqual(resposta.data["notificacoes"][0]["rota"], "/amigos")

    def test_convite_para_email_sem_conta_nao_gera_notificacao(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "ninguem@exemplo.com"}, format="json")
        self.assertEqual(Notificacao.objects.count(), 0)

    def test_aceitar_notifica_quem_convidou(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        convite = self.bia.get(URL_AMIGOS).data["convites_recebidos"][0]["id"]
        self.bia.post(f"{URL_AMIGOS}convites/{convite}/aceitar/")
        resposta = self.ana.get(URL)
        self.assertEqual(resposta.data["notificacoes"][0]["tipo"], "convite_aceito")
        self.assertIn("Bia", resposta.data["notificacoes"][0]["mensagem"])

    def test_recusar_notifica_quem_convidou(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        convite = self.bia.get(URL_AMIGOS).data["convites_recebidos"][0]["id"]
        self.bia.post(f"{URL_AMIGOS}convites/{convite}/recusar/")
        resposta = self.ana.get(URL)
        self.assertEqual(resposta.data["notificacoes"][0]["tipo"], "convite_recusado")


class TesteNotificacoesDeCompartilhamento(TestCase):
    def setUp(self):
        self.ana = cliente_autenticado("ana@exemplo.com", nome="Ana")
        self.bia = cliente_autenticado("bia@exemplo.com", nome="Bia")
        self.amiga, _ = tornar_amigos(self.ana, self.bia)
        # `tornar_amigos` já deixa uma notificação sem ler para cada lado (o
        # convite para a Bia, o aceite para a Ana) — limpa antes de cada teste
        # aqui, para "não lidas" contar só o que o próprio teste gerou.
        self.ana.post(f"{URL}ler-todas/")
        self.bia.post(f"{URL}ler-todas/")
        self.mes = formatar_mes(mes_atual())
        self.categoria = criar_categoria(self.ana, "Casa")
        self.categoria_bia = criar_categoria(self.bia, "Casa")

    def _lancar(self):
        return criar_despesa(
            self.ana,
            self.categoria,
            valor="100.00",
            data=f"{self.mes}-01",
            compartilhamento={"divisao": "igual", "amigos": [str(self.amiga)]},
        )

    def test_compartilhar_notifica_o_amigo(self):
        self._lancar()
        resposta = self.bia.get(URL)
        self.assertEqual(resposta.data["nao_lidas"], 1)
        aviso = resposta.data["notificacoes"][0]
        self.assertEqual(aviso["tipo"], "despesa_compartilhada")
        self.assertIn("Ana", aviso["mensagem"])

    def test_reconhecer_notifica_quem_lancou(self):
        self._lancar()
        pedido = self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"][0]
        self.bia.post(
            f"{API}/compartilhadas/{pedido['id']}/reconhecer/",
            {"categoria": str(self.categoria_bia)},
            format="json",
        )
        aviso = self.ana.get(URL).data["notificacoes"][0]
        self.assertEqual(aviso["tipo"], "despesa_reconhecida")
        self.assertIn("Bia", aviso["mensagem"])

    def test_nao_reconhecer_notifica_quem_lancou(self):
        self._lancar()
        pedido = self.bia.get(f"{API}/compartilhadas/recebidas/").data["pedidos"][0]
        self.bia.post(f"{API}/compartilhadas/{pedido['id']}/nao-reconhecer/")
        aviso = self.ana.get(URL).data["notificacoes"][0]
        self.assertEqual(aviso["tipo"], "despesa_nao_reconhecida")


class TesteApiNotificacoes(TestCase):
    def setUp(self):
        self.ana = cliente_autenticado("ana@exemplo.com", nome="Ana")
        self.bia = cliente_autenticado("bia@exemplo.com", nome="Bia")

    def test_401_sem_token(self):
        from rest_framework.test import APIClient

        resposta = APIClient().get(URL)
        self.assertEqual(resposta.status_code, 401)

    def test_so_ve_as_proprias(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        self.assertEqual(self.ana.get(URL).data["nao_lidas"], 0)
        self.assertEqual(self.bia.get(URL).data["nao_lidas"], 1)

    def test_ler_marca_uma_como_lida(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        notificacao = self.bia.get(URL).data["notificacoes"][0]
        resposta = self.bia.post(f"{URL}{notificacao['id']}/ler/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.bia.get(URL).data["nao_lidas"], 0)

    def test_ler_notificacao_de_outro_usuario_404(self):
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        notificacao = self.bia.get(URL).data["notificacoes"][0]
        resposta = self.ana.post(f"{URL}{notificacao['id']}/ler/")
        self.assertEqual(resposta.status_code, 404)

    def test_ler_todas(self):
        carla = cliente_autenticado("carla@exemplo.com", nome="Carla")
        self.ana.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        carla.post(f"{URL_AMIGOS}convites/", {"email": "bia@exemplo.com"}, format="json")
        self.assertEqual(self.bia.get(URL).data["nao_lidas"], 2)
        resposta = self.bia.post(f"{URL}ler-todas/")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.bia.get(URL).data["nao_lidas"], 0)
