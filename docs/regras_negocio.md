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
* A única exceção ocorre em despesas explicitamente compartilhadas.
* Toda entidade financeira deve possuir um usuário proprietário.

## 2.2 Entidades Vinculadas ao Usuário

As seguintes entidades devem obrigatoriamente estar associadas a um usuário:

* despesas;
* rendas;
* cartões;
* categorias;
* grupos de divisão;
* planejamentos;
* objetivos de reserva;
* investimentos (ativos da carteira).

---

# 3. Categorias de Despesas

## 3.1 Regras Gerais

* Toda despesa deve obrigatoriamente estar associada a uma categoria.
* Categorias são criadas e gerenciadas pelo próprio usuário.
* Uma categoria pode ser reutilizada em múltiplas despesas.
* Categorias possuem apenas finalidade de classificação.
* Categorias não definem limites ou valores financeiros automaticamente.

---

# 4. Despesas

## 4.1 Tipos de Despesa

Uma despesa deve possuir um dos seguintes tipos:

### Fixa

Despesas recorrentes.

**Exemplos:**

* aluguel;
* internet;
* assinatura;
* condomínio.

### Variável

Despesas pontuais ou irregulares.

**Exemplos:**

* lazer;
* compras;
* manutenção;
* alimentação eventual.

---

## 4.2 Estado de Pagamento

Toda despesa deve possuir um status:

* paga;
* não paga.

### Regras

* O status pode ser alterado manualmente pelo usuário.
* Despesas não pagas:

  * devem ser consideradas nas obrigações financeiras;
  * não devem compor o saldo efetivamente pago.

---

# 5. Despesas Parceladas

## 5.1 Criação de Parcelamento

Uma despesa pode ser marcada como parcelada.

Ao criar um parcelamento, o usuário deve informar:

* número total de parcelas;
* data da primeira parcela.

---

## 5.2 Geração Automática de Parcelas

O sistema deve gerar automaticamente as parcelas futuras.

Cada parcela deve:

* possuir valor proporcional ao total da despesa;
* pertencer ao mesmo identificador de parcelamento;
* corresponder a apenas um mês;
* possuir status individual de pagamento.

---

## 5.3 Pagamento de Parcelas

### Regras

* Cada parcela pode ser paga individualmente.
* O pagamento de uma parcela não altera as demais parcelas.
* Parcelas futuras permanecem independentes.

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

### Regras Gerais

* Alterações devem refletir imediatamente nos cálculos financeiros.
* Exclusões devem atualizar relatórios e saldos automaticamente.

---

# 7. Divisão de Despesas

## 7.1 Conceito de Despesa Compartilhada

Uma despesa pode ser compartilhada entre dois ou mais usuários.

Toda despesa compartilhada deve:

* estar vinculada a um grupo de divisão;
* possuir participantes definidos.

---

## 7.2 Tipos de Divisão

### 7.2.1 Divisão Igualitária

O valor total da despesa é dividido igualmente entre os participantes.

---

### 7.2.2 Divisão Proporcional

Cada participante deve possuir um valor base de renda.

O sistema deve:

* calcular automaticamente a porcentagem de participação;
* dividir o valor proporcionalmente;
* manter a proporção fixa até alteração das rendas base.

---

# 8. Cartões de Crédito

## 8.1 Regras Gerais

* O usuário pode cadastrar múltiplos cartões.
* Uma despesa pode estar vinculada a um cartão específico.
* Despesas no cartão devem ser diferenciadas de despesas à vista.
* Parcelamentos no cartão seguem as mesmas regras gerais de parcelamento.

---

# 9. Cálculos Financeiros Mensais

## 9.1 Cálculos Obrigatórios

O sistema deve calcular automaticamente, por mês:

* total de rendas;
* total de despesas;
* total de despesas pagas;
* total de despesas não pagas;
* saldo previsto do mês.

---

## 9.2 Elementos Considerados

Os cálculos devem considerar:

* parcelamentos;
* despesas compartilhadas;
* rendas fixas;
* rendas extras;
* status de pagamento;
* valores guardados;
* planejamentos financeiros.

---

# 10. Guarda de Dinheiro (Reservas e Objetivos)

## 10.1 Conceito Geral

Guardar dinheiro não deve ser tratado como despesa.

### Regras

* Valores guardados reduzem o saldo disponível.
* O valor continua pertencendo ao patrimônio do usuário.
* A guarda de dinheiro deve impactar os cálculos mensais.

---

## 10.2 Objetivos de Reserva

O sistema deve permitir criação de objetivos financeiros (“cofrinhos”).

Cada objetivo deve possuir:

* nome;
* valor alvo;
* descrição opcional.

---

## 10.3 Progresso do Objetivo

O sistema deve exibir:

* valor acumulado;
* percentual concluído.

---

## 10.4 Aportes Manuais

Cada aporte deve:

* possuir valor;
* estar associado a um objetivo;
* possuir mês e ano de referência.

### Impacto Financeiro

O aporte:

* reduz o saldo disponível do mês;
* aumenta o valor acumulado do objetivo.

---

## 10.5 Aportes Automáticos

O sistema deve permitir configuração de percentual automático da renda mensal.

### O percentual deve ser aplicado sobre:

* rendas fixas;
* rendas extras do mês.

---

## 10.6 Distribuição dos Valores

O usuário pode:

* direcionar todo valor para um único objetivo;
* distribuir entre múltiplos objetivos.

### Distribuição Proporcional

* Cada objetivo deve possuir percentual definido.
* A soma dos percentuais deve ser exatamente 100%.

---

## 10.7 Impacto nos Cálculos Financeiros

Valores guardados:

* reduzem o saldo disponível;
* não são contabilizados como despesa.

O saldo mensal deve considerar:

* rendas;
* despesas;
* valores guardados.

---

## 10.8 Histórico e Auditoria

O sistema deve manter histórico completo de:

* aportes;
* alterações;
* exclusões.

Os registros devem poder ser consultados por:

* mês;
* objetivo.

---

## 10.9 Regras de Consistência

* Não deve ser possível guardar valor maior que o saldo disponível.
* Percentuais automáticos devem permanecer entre 0% e 100%.
* A exclusão de objetivos não deve apagar o histórico de aportes.

---

# 11. Planejamento Financeiro

## 11.1 Conceito Geral

O sistema deve permitir planejamentos financeiros voltados para metas futuras.

### Exemplos

* reserva de emergência;
* compra de veículo;
* viagem;
* entrada de imóvel;
* troca de equipamento;
* fundo pessoal;
* investimentos planejados.

---

## 11.2 Tipos de Planejamento

### 11.2.1 Reserva de Emergência

Planejamento voltado para segurança financeira.

#### Modalidades

* reserva simplificada;
* reserva baseada em despesas fixas;
* reserva híbrida.

---

### 11.2.2 Objetivos Financeiros

Planejamento voltado para aquisição de bens ou realização de metas.

**Exemplos:**

* comprar notebook;
* comprar carro;
* fazer viagem;
* comprar celular.

---

## 11.3 Estrutura do Planejamento

Todo planejamento deve possuir:

| Campo       | Descrição                     |
| ----------- | ----------------------------- |
| Nome        | Identificação do planejamento |
| Tipo        | Categoria do planejamento     |
| Valor alvo  | Valor desejado                |
| Valor atual | Valor acumulado               |
| Data alvo   | Data desejada para conclusão  |
| Descrição   | Informação opcional           |
| Status      | Ativo, pausado ou concluído   |

---

## 11.4 Cálculo de Aporte Necessário

O sistema deve calcular automaticamente o valor necessário para atingir o objetivo no prazo definido.

AporteMensalNecessario=\frac{ValorObjetivo-ValorAtual}{QuantidadeDeMeses}

---

## 11.5 Aportes

### 11.5.1 Aportes Manuais

Cada aporte deve:

* possuir valor;
* possuir data;
* estar vinculado ao planejamento;
* impactar imediatamente o progresso da meta.

---

### 11.5.2 Aportes Automáticos

O sistema deve permitir aportes automáticos baseados em percentual da renda mensal.

### Regras

* percentual configurável;
* não pode ser negativo;
* não pode ultrapassar 100%.

---

## 11.6 Distribuição de Valores

O usuário poderá:

* direcionar valores para um único planejamento;
* dividir entre múltiplos planejamentos.

---

## 11.6.1 Distribuição Proporcional

Quando houver múltiplos planejamentos:

* cada planejamento deve possuir percentual próprio;
* a soma dos percentuais deve ser exatamente 100%.

---

## 11.7 Impacto Financeiro

Valores guardados:

* reduzem o saldo disponível;
* não são despesas;
* continuam pertencendo ao patrimônio do usuário.

---

## 11.8 Progresso do Planejamento

O sistema deve exibir:

* valor acumulado;
* valor restante;
* percentual concluído;
* previsão de conclusão.

### Fórmula de Progresso

Progresso=\frac{ValorAtual}{ValorObjetivo}\times100

---

## 11.9 Reserva de Emergência

### 11.9.1 Reserva Simplificada

O usuário define um valor mínimo desejado.

**Exemplo:**
R$ 3.000

---

### 11.9.2 Reserva por Sobrevivência

O sistema calcula automaticamente o valor necessário com base nas despesas fixas.

Reserva=DespesasFixasMensais\times MesesDeSeguranca

---

### 11.9.3 Reserva Híbrida

O sistema utiliza automaticamente o maior valor entre:

* reserva simplificada;
* reserva por sobrevivência.

---

## 11.10 Histórico

O sistema deve manter histórico completo de:

* aportes;
* alterações de metas;
* alterações de percentuais;
* pausas;
* conclusões.

---

## 11.11 Regras de Consistência

* Nenhum aporte pode exceder o saldo disponível do mês.
* Nenhum planejamento pode possuir valor alvo negativo.
* Percentuais automáticos devem permanecer entre 0% e 100%.
* A soma da distribuição percentual deve ser igual a 100%.
* Alterações devem refletir imediatamente nos cálculos financeiros.

---

## 11.12 Planejamentos Concluídos

Um planejamento será considerado concluído quando:

ValorAtual\geq ValorObjetivo

### O sistema poderá:

* manter o planejamento ativo;
* pausar aportes automáticos;
* marcar automaticamente como concluído.

---

## 11.13 Funcionalidades Futuras

Possíveis evoluções futuras:

* projeção com juros compostos;
* rendimento estimado;
* inflação;
* cenários financeiros;
* integração com investimentos;
* simulações automáticas.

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

## 12.6 Fora desta fase

Dividendos, preço médio automático, importação de nota, integração com corretora e gráficos avançados ficam para depois da Fase 4 básica.

---

# 13. Importação de Fatura (Funcionalidade Futura)

## 13.1 Objetivo

O sistema deverá permitir importação de faturas em PDF.

---

## 13.2 Informações Extraídas

O sistema deverá extrair automaticamente:

* data;
* valor;
* descrição da compra.

---

## 13.3 Regras

* Despesas importadas devem ser editáveis.
* O usuário deve validar informações extraídas.

---

# 14. Consistência e Integridade

## 14.1 Regras Gerais

* Nenhuma despesa pode existir sem usuário proprietário.
* Nenhuma renda pode existir fora do período válido.
* Alterações devem refletir imediatamente nos cálculos financeiros.
* O sistema deve preservar integridade histórica dos dados.
* Nenhum registro de domínio é apagado fisicamente (exclusão lógica + auditoria: `docs/auditoria.md`).

---

# 15. Considerações Finais

As regras de negócio descritas neste documento representam a base funcional do sistema **Apprumo** e devem ser respeitadas independentemente da tecnologia utilizada no frontend ou em futuras integrações do sistema.