# Apprumo — Regras de Negócio

## 1. Introdução

Este documento descreve as regras de negócio do sistema **Apprumo**.

As regras aqui definidas orientam o comportamento do sistema, garantindo:

* consistência nos cálculos financeiros;
* integridade dos dados;
* previsibilidade das funcionalidades.

Todas as regras devem ser aplicadas exclusivamente no backend, independentemente da interface utilizada.

---

# 2. Usuários e Isolamento de Dados

## 2.1 Regras Gerais

* Cada usuário possui um conjunto isolado de dados.
* Um usuário não pode visualizar, editar ou excluir dados pertencentes a outro usuário.
* A única exceção são as **despesas compartilhadas entre amigos** (§7): cada participante vê só a despesa compartilhada, a própria parte e a situação de cada um. Nada além disso (outras despesas, rendas, saldo, valor da renda) é visível para o outro.
* Toda entidade financeira deve possuir um usuário proprietário.

## 2.2 Entidades Vinculadas ao Usuário

As seguintes entidades devem obrigatoriamente estar associadas a um usuário:

* despesas (e parcelas);
* rendas;
* categorias;
* cartões e faturas;
* contas bancárias;
* importações de extrato;
* amizades e participações em despesas compartilhadas;
* acertos entre amigos;
* objetivos (inclui a reserva de emergência), aportes e plano de guardar todo mês;
* investimentos (ativos da carteira);
* preferência de aparência;
* preferência do painel inicial e dos gráficos;
* acessos rápidos (dispositivos).

---

## 2.3 Sessão

* A sessão expira após **30 minutos sem uso**. Enquanto o usuário estiver usando o app, ela se renova sozinha.
* Fechar e reabrir o app dentro dos 30 minutos não pede login de novo, em nenhuma plataforma (navegador, app instalado no PC, Android ou iPhone).
* Passados os 30 minutos, o usuário entra de novo com e-mail e senha **ou** com o acesso rápido (§2.4).
* Sair (J4) encerra a sessão na hora, em qualquer momento.
* Excluir a conta ou redefinir a senha encerra todas as sessões abertas do usuário.

---

## 2.4 Acesso Rápido (biometria ou senha do dispositivo)

* O usuário pode ativar o acesso rápido em cada dispositivo: depois, para entrar, basta confirmar com o desbloqueio do próprio aparelho (digital, rosto ou PIN/senha do celular ou do computador).
* É opcional e por dispositivo. E-mail e senha continuam funcionando sempre.
* Só pode ser ativado por quem já está logado com e-mail e senha naquele dispositivo.
* A biometria e o PIN **nunca** saem do aparelho: o sistema guarda apenas uma chave pública (padrão WebAuthn / passkey) e não tem como ver a digital, o rosto ou o PIN.
* O usuário vê a lista dos dispositivos com acesso rápido ativo (nome e último uso) e pode remover qualquer um. A remoção é lógica.
* Excluir a conta desativa todos os acessos rápidos. Redefinir a senha não remove os acessos rápidos, mas a tela de conta mostra a lista para o usuário revisar.
* Toda ativação, uso, falha e remoção de acesso rápido gera registro de auditoria, como no login (`docs/auditoria.md`).

---

# 3. Categorias de Despesas

## 3.1 Regras Gerais

* Toda despesa deve obrigatoriamente estar associada a uma categoria.
* Categorias são criadas e gerenciadas pelo próprio usuário.
* Uma categoria pode ser criada na tela de categorias ou direto no formulário da despesa (última opção da lista, "Adicionar nova categoria"). A nova categoria já fica selecionada na despesa.
* Uma categoria pode ser reutilizada em múltiplas despesas.
* Categorias possuem apenas finalidade de classificação.
* Categorias não definem limites ou valores financeiros automaticamente.
* Nome de categoria é único por usuário (sem diferenciar maiúsculas e minúsculas).

---

# 4. Despesas

## 4.1 Forma de pagamento

Toda despesa tem uma forma de pagamento:

| Forma | Quando usar | Situação ao criar |
| --- | --- | --- |
| À vista | Pix, débito ou dinheiro | **paga**, sempre |
| Conta a pagar | boleto ou conta com vencimento | a pagar |
| No cartão | compra no crédito, uma vez | entra na fatura do cartão (§8) |
| Parcelado | compra no cartão em parcelas | gera as parcelas (§5) |

* Despesa à vista **nasce paga e não pode ser marcada como não paga**. A tela não mostra botão de pagar nela.
* A data tem nome conforme a forma: data do pagamento (à vista), vencimento (conta a pagar), data da compra (cartão e parcelado).

## 4.2 Repetição

* **Variável** ("só desta vez"): impacta só o mês da data.
* **Fixa** ("todo mês"): repete nos meses seguintes até ser encerrada. Exemplos: aluguel, internet, assinatura, condomínio.
* Os **gastos fixos** do mês (soma das despesas fixas) são usados pela reserva de emergência (§11.1).

## 4.3 Situação de pagamento

| Situação | Regra |
| --- | --- |
| Paga | marcada pelo usuário, ou à vista |
| A pagar | conta a pagar ainda não paga, dentro do vencimento |
| Atrasada | a pagar com o vencimento já passado (calculada pelo backend; não é gravada) |

* O usuário marca uma conta a pagar como paga e pode **tirar a marca de paga** depois.
* Despesas não pagas:
  * devem ser consideradas nas obrigações financeiras;
  * não devem compor o saldo efetivamente pago.

## 4.4 Edição e exclusão

* Toda despesa pode ser editada e excluída (exclusão lógica, §16).
* Excluir uma despesa compartilhada a tira de todos os participantes, que são avisados (§7.5).

---

# 5. Despesas Parceladas

## 5.1 Criação de Parcelamento

Parcelar é uma forma de pagamento no cartão (§4.1).

Ao criar um parcelamento, o usuário informa:

* valor total da compra;
* número de parcelas (campo numérico, de 2 a 48);
* data da compra;
* cartão.

## 5.2 Geração Automática de Parcelas

O sistema gera todas as parcelas na criação.

Cada parcela deve:

* ter o valor do total dividido pelo número de parcelas, truncado em centavos; a **diferença de centavos vai na última parcela**;
* pertencer ao mesmo identificador de parcelamento;
* cair na fatura do mês correspondente, pela regra de fechamento do cartão (§8.2);
* entrar nas despesas do mês em que vence;
* possuir situação individual de pagamento.

## 5.3 Situação e pagamento das parcelas

| Situação | Regra |
| --- | --- |
| Paga | já paga |
| Atrasada | não paga e com vencimento passado |
| Próxima parcela | a primeira não paga, ainda dentro do vencimento |
| Parcela futura | as demais não pagas |

* Cada parcela é paga individualmente e o pagamento de uma não altera as demais.
* As parcelas são pagas **em ordem**: ao acionar "Pagar próxima parcela" numa parcela futura, o sistema paga a primeira parcela em aberto.
* Editar a compra parcelada (valor total ou número de parcelas) regera só as parcelas não pagas.

---

# 6. Rendas

## 6.1 Tipos de Renda

### Renda Fixa

Valores recorrentes mensais.

**Exemplos:**

* salário;
* pensão;
* aposentadoria.

### Renda Extra

Valores não recorrentes.

**Exemplos:**

* freelance;
* bônus;
* comissão.

---

## 6.2 Regras de Aplicação

### Renda Fixa

* Deve ser considerada automaticamente nos meses subsequentes.

### Renda Extra

* Deve impactar apenas o mês associado.
* O mês de referência é escolhido como mês e ano (sem dia).

### Regras Gerais

* Alterações devem refletir imediatamente nos cálculos financeiros.
* Exclusões devem atualizar relatórios e saldos automaticamente.

---

# 7. Amigos e Despesas Compartilhadas

## 7.1 Amizade

* Um usuário adiciona um amigo pelo **e-mail da conta do amigo no Apprumo**. O amigo recebe um convite e precisa aceitar.
* Enquanto o convite não for aceito, não dá para dividir despesas com essa pessoa. Quem convidou pode cancelar o convite.
* O pedido de amizade não revela se o e-mail tem conta: a resposta é sempre "convite enviado".
* Qualquer um dos dois pode remover a amizade. Ao remover:
  * despesas já reconhecidas continuam nas despesas de cada um;
  * o que estiver aguardando reconhecimento é cancelado e volta inteiro para quem lançou;
  * valores ainda não acertados continuam no histórico dos dois.
* Amigos veem um do outro só nome, e-mail e o que dividiram.

## 7.2 Despesa compartilhada

* Quem lança a despesa é quem pagou. No formulário, liga "Despesa compartilhada", escolhe um ou mais amigos e a forma de divisão.
* Vale para qualquer forma de pagamento (à vista, conta a pagar, cartão, parcelado). No parcelado, a divisão vale para cada parcela.
* Só quem lançou edita ou exclui a despesa. O amigo só reconhece ou não reconhece.

## 7.3 Formas de divisão

| Forma | Regra |
| --- | --- |
| Meio a meio / partes iguais | total dividido igualmente entre quem lançou e os amigos; centavos que sobrarem ficam na parte de quem lançou |
| % da renda | cada um paga na proporção da própria renda do mês de referência da despesa (soma das rendas fixas e extras) |
| Valor de cada um | quem lançou digita a parte de cada amigo; a parte dele é o restante |
| Compra do amigo | só no cartão: a compra foi do amigo usando o cartão de quem lançou; o amigo fica com 100% (com vários amigos, partes iguais) |

### Regras da divisão

* Na divisão por % da renda, cada participante vê **só as porcentagens**, nunca o valor da renda dos outros. O cálculo é do backend.
* A proporção é calculada quando a despesa é compartilhada e fica fixa naquela despesa. Só muda se a despesa for editada.
* Se um participante não tiver renda no mês, a divisão por % da renda é recusada com mensagem explicando o motivo.
* No "valor de cada um", a soma das partes dos amigos não pode passar do total. Nenhuma parte pode ser negativa.
* Arredondamento: 2 casas, `ROUND_HALF_UP`. A soma das partes é sempre igual ao total.

## 7.4 Reconhecimento

Cada amigo da despesa tem uma situação própria:

| Situação | Para quem lançou | Para o amigo |
| --- | --- | --- |
| Aguardando reconhecer | a despesa conta **inteira** nas despesas de quem lançou | aparece em "Para você reconhecer"; não entra nas despesas dele |
| Reconhecida | só a **sua parte** conta nas suas despesas; a parte do amigo vira "te deve" | a parte dele entra nas despesas dele, como a pagar ao amigo, no mês da data da despesa |
| Não reconhecida | volta a contar inteira para quem lançou, que é avisado | some dos pedidos dele |

* O amigo reconhece com "Reconheço esta despesa" ou recusa com "Não reconheço".
* Ao reconhecer, o amigo escolhe a categoria da parte dele (sugestão: a mesma de quem lançou).
* Quem lançou pode reenviar um lembrete para quem ainda não respondeu.
* Editar valor, data ou divisão de uma despesa reconhecida **volta a situação para "aguardando reconhecer"** para todos os amigos. Editar só a descrição ou a categoria de quem lançou não exige novo reconhecimento.
* Na compra do amigo no cartão, a compra aparece na fatura de quem lançou, mas, depois de reconhecida, **não entra nas despesas de quem lançou**.

## 7.5 Saldos e acertos

* "Te deve" de um amigo = soma das partes reconhecidas dele ainda não acertadas. "Você deve" é o mesmo do outro lado.
* O que está aguardando reconhecimento aparece separado, como "aguardando reconhecer", e não entra no "te deve".
* Quem recebeu registra o **acerto**: valor e data. O acerto abate o que o amigo deve, da despesa mais antiga para a mais nova.
* O acerto **não é renda nem despesa**: a parte do amigo já não contava nas despesas de quem recebeu. Do lado do amigo, a parte acertada fica como paga.
* Acerto maior que o valor devido é recusado.
* Excluir uma despesa compartilhada a tira das despesas de todos e avisa os participantes. Partes já acertadas ficam no histórico.

---

# 8. Cartões de Crédito

## 8.1 Cadastro

* O usuário pode cadastrar múltiplos cartões, com: nome, final do número (4 dígitos, opcional), limite, dia de fechamento e dia de vencimento.
* O sistema **nunca** pede nem guarda o número completo, a validade ou o código de segurança.
* Excluir um cartão é lógico: as compras já lançadas ficam no histórico e as parcelas futuras deixam de ser previstas.

## 8.2 Fatura

* Cada cartão tem uma fatura por mês. A fatura reúne as compras feitas do dia seguinte ao fechamento anterior até o dia do fechamento.
* Compra feita depois do fechamento cai na fatura seguinte.
* Cada parcela de um parcelamento entra na fatura do mês em que vence.
* Situação da fatura: **aberta** (antes do fechamento), **fechada · a pagar**, **paga**, **atrasada** (fechada, não paga, vencimento passado).
* O usuário marca a fatura como paga e pode tirar a marca. Importar o pagamento da fatura no extrato da conta também a marca como paga (§13.3).
* A tela do cartão mostra, da fatura do mês escolhido: total, a sua parte e quanto dela é de amigos (§7), e a lista de lançamentos. Uma compra parcelada abre a lista das parcelas dela.

## 8.3 Limite

* **Comprometido** = compras e parcelas ainda não pagas no cartão, incluindo parcelas futuras.
* Limite disponível = limite − comprometido. Só informativo: o sistema não bloqueia compra acima do limite.

---

# 9. Cálculos Financeiros Mensais

## 9.1 Cálculos Obrigatórios

O sistema deve calcular automaticamente, por mês:

* total de rendas;
* total de despesas (a sua parte nas compartilhadas reconhecidas);
* total de despesas pagas;
* total de despesas não pagas;
* total guardado nos objetivos;
* saldo previsto do mês;
* a receber de amigos (reconhecido) e aguardando reconhecer.

---

## 9.2 Elementos Considerados

Os cálculos devem considerar:

* parcelamentos;
* despesas compartilhadas, conforme a situação de reconhecimento (§7.4);
* rendas fixas;
* rendas extras;
* status de pagamento;
* valores guardados (aportes confirmados, §10.4 e §11.3);
* aportes em investimentos que tiram do saldo do mês (§12.3).

Fórmulas: `docs/calculos_financeiro.md`.

---

# 10. Objetivos

## 10.1 Conceito Geral

Objetivo é dinheiro guardado para algo: uma viagem, um celular novo, a reserva de emergência. Planejamento, cofrinho e reserva são o mesmo conceito: **objetivo**.

Guardar dinheiro **não** é despesa.

* Valores guardados reduzem o saldo disponível do mês.
* O valor continua pertencendo ao patrimônio do usuário.

## 10.2 Estrutura

| Campo | Descrição |
| --- | --- |
| Nome | ex.: Viagem de férias |
| Tipo | `objetivo` (com valor e data) ou `reserva_emergencia` (§11.1) |
| Valor alvo | maior que zero; na reserva, pode ser calculado (§11.1) |
| Data alvo | mês e ano; obrigatória no `objetivo`, opcional na reserva |
| Valor guardado | soma dos aportes menos os resgates (calculado) |
| Descrição | opcional |
| Status | `ativo`, `pausado` ou `concluido` |

## 10.3 Quanto guardar por mês

O sistema calcula a média mensal necessária para chegar no alvo na data:

`MediaMensal = (ValorAlvo − ValorGuardado) / MesesRestantes`

* Meses restantes contam do próximo mês até o mês da data alvo, inclusive.
* A média é **recalculada** a cada aporte ou resgate: se num mês o usuário guardar mais ou menos, a média dos meses seguintes muda.
* Sem data alvo (reserva sem data), não há média: a tela mostra o valor planejado no "Guardar todo mês" (§11.3) e a previsão de quando termina nesse ritmo.
* Data alvo no passado ou no mês atual é recusada.

## 10.4 Aporte e resgate

* **Aporte:** o usuário digita o valor no campo do objetivo e confirma. Tem valor, data e objetivo.
  * reduz o saldo disponível do mês;
  * aumenta o valor guardado;
  * não pode ser maior que o saldo disponível do mês.
* **Resgate:** devolve dinheiro do objetivo para o saldo do mês. Não pode ser maior que o valor guardado.

## 10.5 Progresso

O sistema exibe valor guardado, valor que falta, percentual concluído e previsão de conclusão.

`Progresso = ValorGuardado / ValorAlvo × 100`

O objetivo fica **concluído** quando o valor guardado alcança o alvo. O plano de guardar todo mês desse objetivo para.

## 10.6 Histórico

* Todo aporte, resgate e alteração fica no histórico, consultável por mês e por objetivo.
* Excluir um objetivo devolve o valor guardado ao saldo do mês da exclusão e **não** apaga o histórico.

## 10.7 Regras de Consistência

* Nenhum aporte pode exceder o saldo disponível do mês.
* Nenhum objetivo pode ter valor alvo negativo ou zero.
* Percentuais do simulador ficam entre 0% e 100%.
* Alterações refletem imediatamente nos cálculos.

---

# 11. Reserva de Emergência, Simulador e Guardar Todo Mês

## 11.1 Reserva de emergência

Um tipo pronto de objetivo, opcional. A tela explica o que é: dinheiro só para imprevistos (perda de renda, saúde, conserto urgente).

| Modelo | Alvo |
| --- | --- |
| 3 meses (básica) | gastos fixos atuais × 3 |
| 6 meses (a mais indicada) | gastos fixos atuais × 6 |
| 12 meses (renda instável) | gastos fixos atuais × 12 |
| Personalizar | o **maior** entre N meses de gastos fixos (1 a 36) e um valor fixo informado; pode usar só um dos dois |

* "Gastos fixos atuais" = soma das despesas fixas do mês corrente (§4.2). Quando os gastos fixos mudam, o alvo da reserva acompanha.
* A data alvo é opcional. Com data, vale a média mensal do §10.3.
* Cada usuário tem no máximo uma reserva de emergência.

## 11.2 Simulador

* Aba própria em Objetivos. O usuário informa a renda do mês (vem preenchida com a do sistema) e uma porcentagem para cada objetivo.
* O sistema mostra, por objetivo: quanto dá por mês, quando termina nesse ritmo e se fica no prazo.
* Mostra o total e avisa se passa da sobra do mês (rendas − despesas).
* **Nada é salvo** até o usuário aplicar. "Usar estes valores" leva os valores para o "Guardar todo mês".

## 11.3 Guardar todo mês

* O usuário define um valor por objetivo e um dia do mês (1 a 28) para ser lembrado.
* O Apprumo **não movimenta dinheiro no banco**. No dia combinado, ele pede a confirmação de cada objetivo:
  * **Confirmar** o valor planejado;
  * **Enviei outro valor** (digita o valor real);
  * **Não enviei** este mês.
* Só o valor confirmado vira aporte: entra no objetivo e sai do saldo do mês. A confirmação pode ser corrigida depois.
* Confirmação pendente não entra em nenhum cálculo.

---

# 12. Investimentos e demonstrativo da carteira

Funcionalidade de **Fase 4** (`docs/roadmap.md`). Não entra no MVP. Cadastro manual da carteira; o sistema é o demonstrativo. Sem corretora, Open Finance nem cotação automática nesta fase.

## 12.1 Conceito

O usuário registra cada **ativo** que possui. O backend agrega a **carteira**: totais, rentabilidade e distribuição. Não é só um valor solto de “patrimônio investido”.

Investimento **não** é despesa. Aporte na carteira reduz o saldo disponível (dinheiro sai do caixa). Resgate aumenta o saldo disponível.

Cálculos da carteira só em serviços de `apps/investimentos`. O Angular só exibe o que a API devolver.

## 12.2 Ativo

Todo ativo pertence a um usuário e deve ter:

| Campo | Descrição |
| --- | --- |
| Nome | Ex.: Tesouro Selic, PETR4, fundo X |
| Tipo | `renda_fixa`, `acao`, `fii`, `tesouro`, `cripto`, `fundo`, `outro` |
| Instituição | Corretora ou banco (texto livre) |
| Valor aplicado | Soma do que foi investido (custo) |
| Valor atual | Marcação informada pelo usuário |
| Quantidade | Opcional (cotas, ações) |
| Data da aplicação inicial | Opcional |
| Observação | Opcional |
| Status | `ativo` ou `encerrado` |

Sem `usuario_id` no body. Isolamento igual às demais entidades.

## 12.3 Movimentações

Cada alteração de caixa na carteira gera histórico:

* **aporte** — aplica dinheiro; exige saldo disponível; aumenta `valor_aplicado` e `valor_atual`;
* **resgate** — sai da carteira para o caixa; reduz posição; não pode resgatar acima do `valor_atual`;
* **atualizacao_valor** — só corrige `valor_atual` (marcação a mercado); **não** mexe no saldo em caixa.

Não apagar histórico ao encerrar o ativo.

## 12.4 Demonstrativo (somente leitura)

A API de demonstrativo devolve, sempre calculada no backend:

* lista de ativos ativos (aplicado, atual, resultado, rentabilidade %);
* totais da carteira: aplicado, atual, resultado (`atual − aplicado`);
* rentabilidade da carteira: `(atual − aplicado) / aplicado` (zero se aplicado = 0);
* distribuição percentual por tipo e por ativo, sobre o **valor atual**.

Arredondamento: 2 casas, `ROUND_HALF_UP`. Percentual da distribuição também com 2 casas; a soma pode ser ajustada no último item para fechar 100%.

## 12.5 Relação com o saldo

* **Saldo atual** (caixa) não inclui valor na carteira. Fórmula em `docs/calculos_financeiro.md` permanece.
* **Patrimônio investido** = soma dos `valor_atual` dos ativos `ativo`.
* **Patrimônio total** (visão futura, se a tela pedir): saldo atual + reserva guardada + patrimônio investido. Não misturar os três no mesmo campo.

## 12.6 Tirar do saldo do mês

* Ao cadastrar um ativo ou registrar um aporte, o usuário marca se o valor **sai do saldo do mês da aplicação** (o dinheiro saiu da conta naquele dia). Marcado, o aporte reduz o saldo disponível daquele mês; desmarcado, só registra a posição (ex.: ativo antigo).
* Aplicação importada do extrato (§13.3) já vem marcada.

## 12.7 Gráfico da carteira

* O demonstrativo devolve a distribuição por **tipo**, por **ativo** e por **instituição**.
* Tipo de gráfico, agrupamento, cores e exibição de valores/porcentagens são preferência visual do usuário (§14.6).
* Ganho é sempre verde e perda sempre vermelha, em qualquer paleta.

## 12.8 Fora desta fase

Dividendos, preço médio automático, importação de nota, integração com corretora e gráficos avançados ficam para depois da Fase 4 básica.

---

# 13. Importação de Extrato e Contas Bancárias

## 13.1 Contas bancárias

* Módulo próprio no menu. O usuário cadastra as contas de onde vêm os extratos: banco, tipo (`corrente`, `digital`, `poupanca`) e apelido.
* O sistema **não** se conecta ao banco nem pede senha dele: o usuário exporta o extrato no app do banco e envia.
* A tela mostra, por conta, o último extrato importado e quantos lançamentos vieram dele.
* Excluir uma conta é lógico: os lançamentos importados continuam; só não dá mais para importar dela.
* Cartão de crédito não é conta bancária: fica em Cartões (§8).

## 13.2 Envio do arquivo

* Tipo de extrato: **extrato da conta** (escolhe a conta) ou **fatura do cartão** (escolhe o cartão).
* Período: **mês inteiro** (mês e ano) ou **datas exatas** (de/até).
* Formatos: OFX e CSV funcionam com qualquer banco. **PDF só é marcado como suportado para bancos e tipos de extrato testados** com extratos reais; para os outros, a tela recomenda OFX/CSV e avisa que o PDF precisa de conferência linha a linha.
* Limite de 10 MB. O arquivo é lido e **descartado**; só ficam os lançamentos confirmados.

## 13.3 Como cada linha vira lançamento

| No extrato da conta | Vira |
| --- | --- |
| Saída comum (Pix, débito, compra) | despesa à vista, paga |
| Saída que bate com conta a pagar já lançada | concilia: marca a conta como paga, sem duplicar |
| Entrada | renda extra (ou concilia com renda fixa já lançada) |
| Pagamento de fatura | marca a fatura do cartão como paga; não é despesa |
| Aplicação em investimento | aporte no ativo, tirando do saldo do mês; não é despesa |

| Na fatura do cartão | Vira |
| --- | --- |
| Compra | despesa no cartão, naquela fatura |
| Parcela de compra já lançada | concilia com a parcela, sem duplicar |
| Estorno | abate a fatura |
| Pagamento da fatura anterior | só confirma o pagamento; não é renda |

* Duplicidade: lançamento com mesma data, valor e descrição (ou já conciliado) não é criado de novo.
* A categoria é sugerida pelo que o usuário já lançou com descrição parecida.

## 13.4 Revisão

* **Tudo vem marcado para importar.** O usuário desmarca o que não quiser (ou usa "Desmarcar todos").
* Cada linha tem **Corrigir**, que abre um formulário com: data, descrição, valor, o que a linha vira, categoria e a opção de **despesa compartilhada** (amigos e divisão, §7). Na fatura do cartão, existe também "compra do amigo".
* A revisão mostra: selecionados, despesas (a sua parte), entradas e a receber de amigos.
* Ao confirmar, os lançamentos entram nos meses das datas. Compartilhadas são enviadas aos amigos para reconhecer (§7.4).
* Cada importação fica no histórico: período, conta ou cartão, data e quantidade de lançamentos.

---

# 14. Personalização

## 14.1 Conceito

O usuário escolhe como o app aparece para ele: modo, paleta de cores, o painel inicial e os gráficos.

É preferência visual. Não altera nenhum valor, cálculo ou regra financeira.

As preferências pertencem ao **usuário**, não ao dispositivo: ficam salvas no backend e valem em qualquer dispositivo ou plataforma em que ele entrar.

* Vale para as três preferências: aparência (§14.2), painel inicial (§14.5) e gráfico da carteira (§14.6).
* Ao entrar num aparelho, o app carrega as preferências da conta. O que o usuário muda no celular aparece no computador (e o contrário) na próxima vez que a tela abrir ou atualizar.
* O cache local do aparelho serve só para abrir mais rápido; em conflito, vale o que está no backend.

---

## 14.2 Preferência de Aparência

Cada usuário possui no máximo uma preferência de aparência.

| Campo | Descrição |
| --- | --- |
| Modo | `claro`, `escuro` ou `sistema` (segue o dispositivo) |
| Paleta | `azul`, `ardosia`, `verde`, `roxo`, `laranja`, `grafite` ou `personalizada` |
| Cor primária | `#RRGGBB`; obrigatória só na `personalizada` |
| Cores dos gráficos | lista de 7 cores `#RRGGBB`; só na `personalizada` (opcional: sem elas, são geradas a partir da primária) |

Sem preferência salva, vale o padrão: modo `sistema`, paleta `azul`.

---

## 14.3 Paletas

* Cada paleta tem uma **cor primária** (com os tons derivados dela: forte, texto, suave, fundo e hover) e **7 cores de gráfico**.
* A tela de aparência mostra a paleta de cada tema: a primária, os tons e as 7 cores de gráfico.
* `ardosia` usa os tons da logo do Apprumo.
* Na `personalizada`, o usuário escolhe a primária e, se quiser, cada uma das 7 cores de gráfico. "Gerar a partir da cor principal" cria as 7 automaticamente.

---

## 14.4 Regras

* A paleta vale no **app inteiro**: menu, botões, etiquetas, cabeçalhos de tabela, barras de progresso e todos os gráficos.
* As paletas pré-definidas são uma lista fechada mantida pelo sistema. Paleta inexistente é recusada.
* Legibilidade: a cor primária precisa de contraste mínimo de **4,5:1 com o branco**, que é a cor do texto dos botões (WCAG 2.2, texto normal). Cor abaixo disso é recusada com mensagem explicando o motivo.
* Os tons derivados da primária são calculados sempre pela mesma regra, para o tema nunca ficar inconsistente.
* Cores com significado fixo **não** são personalizáveis: sucesso, perigo, aviso e as de força de senha. Ganho é verde e perda vermelha; valor negativo ou atrasado usa a cor de perigo em qualquer tema.
* O usuário pode restaurar o padrão a qualquer momento.
* Ao escolher modo, tema ou cores, o app aplica **na hora**, em todas as telas, como prévia. A preferência só muda quando o usuário **salva**; até lá, nada vai para o backend e os outros aparelhos continuam com a aparência salva.
* Se o usuário tentar sair da tela de aparência com mudança não salva, o app avisa e oferece salvar, sair sem salvar (volta para a aparência salva) ou continuar editando.
* O modo escuro muda fundo, superfícies, textos e bordas do app inteiro; os tons claros da cor primária viram tons escuros e o texto sobre eles clareia. Ganho, perda e valores atrasados ficam mais claros no escuro para manter a leitura.
* Preferência inválida (vinda do banco ou do cache do dispositivo) não gera erro para o usuário: o app usa o padrão.
* A validação (paleta existente, formato das cores, contraste) é do backend. Derivar os tons e pré-visualizar é apresentação e fica no frontend.
* Alterar a aparência não gera histórico além da trilha da entidade (`atualizado_em` / `atualizado_por`).

---

## 14.5 Painel inicial

O início é um painel de quadros que o usuário organiza.

| Quadro | Tipos e modelos |
| --- | --- |
| Resumo do mês | quadrinhos escolhidos (abaixo) |
| Gastos por categoria | barras (horizontais, com nome na barra, colunas); pizza (pizza, rosca, meia-lua); tabela (simples, com barras) |
| Rendas e despesas · 6 meses | barras (lado a lado, só a sobra); linhas (retas, com área, com pontos) |
| Próximas a pagar | lista (cartões, linha do tempo) |
| Objetivos | progresso (barras, anéis) |
| Carteira | número (só o total, com distribuição); pizza (pizza, rosca, meia-lua); barras (horizontais, com nome na barra) |
| Faturas dos cartões | lista |
| Acertos com amigos | lista |

* Por quadro, o usuário define: se aparece, a **ordem** (arrastando ou com ← →), o **tamanho** (1/3, 1/2, 2/3 ou linha inteira), o tipo e o modelo do gráfico e se mostra valores e porcentagens.
* No **resumo do mês**, o usuário escolhe quais quadrinhos aparecem, a ordem, qual fica **em destaque** (no máximo um) e quais ficam **largos**. Quadrinhos: rendas, despesas, já pagas, a pagar, guardado no mês, saldo previsto, amigos te devem, faturas do mês, investido no mês.
* Padrão: resumo (linha inteira; rendas, despesas, já pagas, a pagar, guardado e saldo previsto em destaque), gastos por categoria em barras horizontais (2/3), próximas a pagar (1/3), objetivos (1/2) e carteira com distribuição (1/2). "Restaurar padrão" volta a ele.
* Os números de cada quadro vêm da API. Trocar tipo ou modelo só muda a forma de mostrar.
* **No celular** a mesma preferência é mostrada de outro jeito, sem perder nada:
  * o quadrinho em destaque do resumo aparece grande no topo; os outros quadrinhos visíveis ficam num carrossel, na ordem escolhida;
  * os gráficos e listas visíveis aparecem **um por vez**, escolhidos por abas na ordem escolhida, cada um com o tipo e o modelo salvos;
  * o tamanho (1/3, 1/2, 2/3, linha inteira) não se aplica: no celular cada quadro ocupa a largura toda;
  * personalizar no celular (ligar, ordenar, tipo, modelo, destaque) muda a mesma preferência usada no computador.
* Combinação inválida (tipo ou modelo que o quadro não tem, tamanho fora da lista) é recusada; preferência inválida salva antes cai no padrão sem erro para o usuário.

---

## 14.6 Gráfico da carteira

* Na carteira, "Personalizar gráfico" define: tipo (pizza, rosca, meia-lua, barras, tabela), agrupamento (tipo, ativo, instituição), cores (as do tema, vibrante, suave ou escolher cada cor) e se mostra valores em reais e porcentagens.
* Fica salvo junto das preferências do painel. Ganho verde e perda vermelha não mudam.

---

# 15. Uso sem Internet e Sincronização (Funcionalidade Futura)

## 15.1 Objetivo

O sistema deverá permitir consultar dados e registrar lançamentos sem conexão, enviando tudo ao servidor quando a conexão voltar.

---

## 15.2 Regras

* O servidor continua sendo a fonte da verdade. Regras e cálculos continuam exclusivamente no backend.
* Offline, o app mostra os últimos dados recebidos da API, com a data e hora da última atualização.
* Saldo e totais **não** são recalculados no dispositivo. Havendo lançamentos pendentes, a tela avisa que os números ainda não os consideram.
* Lançamentos feitos offline ficam **pendentes** e são enviados na ordem em que foram feitos.
* Ao sincronizar, o backend valida cada lançamento com as mesmas regras do uso online.
* Lançamento recusado (ex.: aporte maior que o saldo disponível, §10.7) fica marcado como recusado, com a mensagem da API, até o usuário corrigir ou descartar. Nada é descartado sem o usuário ver.
* O id (UUID) do lançamento offline é gerado no dispositivo. Reenviar o mesmo id não duplica o registro (envio idempotente).
* Conflito de edição: se o registro mudou no servidor depois da versão que o dispositivo editou, o backend recusa a alteração e o usuário escolhe qual versão manter. Não existe "a última gravação vence" automática para dados financeiros.
* Exclusão feita offline também é lógica (§16).
* A sincronização acontece ao reconectar, ao abrir o app e periodicamente com ele aberto. Não depende do fechamento do app (navegadores e celulares não garantem executar nada nesse momento).
* Ao sair (J4) ou excluir a conta (J5), os dados locais e a fila são apagados do dispositivo. Havendo pendentes, o usuário é avisado antes.

---

# 16. Consistência e Integridade

## 16.1 Regras Gerais

* Nenhuma despesa pode existir sem usuário proprietário.
* Nenhuma renda pode existir fora do período válido.
* Alterações devem refletir imediatamente nos cálculos financeiros.
* O sistema deve preservar integridade histórica dos dados.
* Nenhum registro de domínio é apagado fisicamente (exclusão lógica: `docs/auditoria.md`).

---

# 17. Considerações Finais

As regras de negócio descritas neste documento representam a base funcional do sistema **Apprumo** e devem ser respeitadas independentemente da tecnologia utilizada no frontend ou em futuras integrações do sistema.