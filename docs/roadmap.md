# Roadmap

Ordem dos **domínios**. Telas, endpoints e campos por objetivo do usuário: `docs/jornadas.md`. Não pular fase. Uma jornada por PLAN.

## MVP
- autenticação — jornadas J1 a J5 (API pronta)
- categorias — J6 (API pronta: `apps/financeiro`)
- despesas — J7, J8 (API pronta: à vista e conta a pagar, fixa mês a mês)
- rendas — J9 (API pronta)
- saldo do mês — J10 (API pronta: `GET /resumo-mes/`)

## Fase 2
- cartões — J11, J12 (API pronta: `apps/cartoes`)
- parcelamentos — J13, J14 (API pronta: `apps/parcelamentos`)
- fatura do cartão — J25 (API pronta)

## Fase 3
- objetivos (planejamento e reserva viraram objetivo) — J15 (API pronta: `apps/objetivos`)
- reserva de emergência — J16 (API pronta)
- simulador e guardar todo mês — J17 (API pronta)

## Fase 4
- investimentos: cadastro de ativos e **demonstrativo da carteira** (totais, rentabilidade, distribuição) — J18 a J20 (API pronta: `apps/investimentos`)
- painel inicial personalizável — J21 (API pronta: `apps/painel` + preferência do painel)

## Fase 5
- amigos — J26 (API pronta: `apps/amigos`)
- despesas compartilhadas e acertos — J27 (API pronta)
- contas bancárias — J28 (API pronta: `apps/contas`)
- importação de extrato e fatura — J29 (API pronta: `apps/importacoes`)

## Ajustes de uso
- vale alimentação/refeição com saldo separado (API pronta: forma `vale`, renda `no_vale`, `resumo.vale`)
- dinheiro guardado antes do app nos objetivos (API pronta: `ja_guardado`, `tira_do_saldo`)
- importação de planilha .xlsx (API pronta: `tipo=planilha`)
- categorias padrão no cadastro (API pronta)

## Transversal (depois do MVP de autenticação; posição a confirmar)
- aparência — J22 (API pronta: `/auth/usuario/aparencia/`)
- preferência do painel — parte de J21 (API pronta: `/auth/usuario/painel/` e `GET /painel/?mes=`)
- instalar como app — J23 (só frontend, sem API)
- sessão de 30 min por inatividade — ajuste em J4 (`docs/regras_negocio.md` §2.3)
- acesso rápido com biometria / senha do celular — J24 (depois de definir o domínio final do frontend)

## Fase 6
- empréstimos (concedidos e tomados), com plano de parcelas e visão consolidada "a receber"/"a pagar" — API pronta: `apps/emprestimos`

## Futuro
- uso sem internet e sincronização — `docs/regras_negocio.md` §15
