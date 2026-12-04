from django.test import TestCase
from rest_framework.test import APIClient

from apps.autenticacao.helpers.painel import padrao
from apps.autenticacao.models import PreferenciaPainel

URL = "/api/v1/auth/usuario/painel/"


def _cliente(email):
    cliente = APIClient()
    cadastro = cliente.post(
        "/api/v1/auth/cadastro/",
        {"nome": "Ana", "email": email, "senha": "senha-segura-1"},
        format="json",
    )
    cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {cadastro.data['access']}")
    return cliente


class TestePreferenciaPainel(TestCase):
    def setUp(self):
        self.cliente = _cliente("ana@exemplo.com")

    def test_sem_preferencia_devolve_o_padrao(self):
        resposta = self.cliente.get(URL)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["quadros"], padrao()["quadros"])
        destaques = [q["id"] for q in resposta.data["resumo"] if q["destaque"]]
        self.assertEqual(destaques, ["saldo_previsto"])

    def test_primeiro_patch_completa_com_o_padrao(self):
        resumo = [{"id": "rendas", "visivel": True, "destaque": True, "largo": True}]
        resposta = self.cliente.patch(URL, {"resumo": resumo}, format="json")
        self.assertEqual(resposta.status_code, 200)
        salvo = PreferenciaPainel.objects.get()
        self.assertEqual(salvo.resumo[0]["id"], "rendas")
        self.assertEqual(salvo.quadros, padrao()["quadros"])

    def test_recusa_modelo_que_o_quadro_nao_tem(self):
        quadros = [
            {
                "id": "categorias",
                "visivel": True,
                "tamanho": 4,
                "tipo": "linhas",
                "modelo": "retas",
            }
        ]
        resposta = self.cliente.patch(URL, {"quadros": quadros}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn("quadros", resposta.data["erros"])

    def test_recusa_tamanho_fora_da_lista(self):
        quadros = [
            {
                "id": "proximas",
                "visivel": True,
                "tamanho": 5,
                "tipo": "lista",
                "modelo": "cartoes",
            }
        ]
        resposta = self.cliente.patch(URL, {"quadros": quadros}, format="json")
        self.assertEqual(resposta.status_code, 400)

    def test_recusa_dois_destaques(self):
        resumo = [
            {"id": "rendas", "destaque": True},
            {"id": "despesas", "destaque": True},
        ]
        resposta = self.cliente.patch(URL, {"resumo": resumo}, format="json")
        self.assertEqual(resposta.status_code, 400)

    def test_preferencia_invalida_salva_antes_cai_no_padrao(self):
        self.cliente.patch(URL, {"resumo": [{"id": "rendas"}]}, format="json")
        PreferenciaPainel.objects.update(quadros=[{"id": "quadro_que_saiu"}])
        resposta = self.cliente.get(URL)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["quadros"], padrao()["quadros"])

    def test_salva_grafico_da_carteira(self):
        grafico = {
            "tipo": "barras",
            "agrupar": "instituicao",
            "cores": "personalizadas",
            "cores_personalizadas": ["#112233"],
            "mostrar_valores": False,
            "mostrar_percentuais": True,
        }
        resposta = self.cliente.patch(
            URL, {"grafico_carteira": grafico}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["grafico_carteira"]["agrupar"], "instituicao")

    def test_usuario_nao_ve_painel_de_outro(self):
        self.cliente.patch(
            URL, {"resumo": [{"id": "rendas", "destaque": True}]}, format="json"
        )
        outro = _cliente("bia@exemplo.com")
        self.assertEqual(outro.get(URL).data["resumo"], padrao()["resumo"])
