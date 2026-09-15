# Planos de implementação

Arquivos gerados por `/nova-feature` e `/melhoria` (skill `criar-plano`).
São o contrato da implementação — não pular a fase de testes.

Nome: `PLAN-<slug>.md` (ex.: `PLAN-despesas-fixas.md`). Texto do PLAN em pt-BR.

## Modelo

```markdown
# PLAN: <título>

## Objetivo
## App
(apps/ conforme docs/arquitetura.md)

## Docs lidos
- docs/regras_negocio.md (seção)
- docs/api_rest.md
- docs/calculos_financeiro.md (se couber)

## Fora de escopo
(docs/roadmap.md)

## Portões
- [ ] DB / migration
- [ ] Contrato HTTP
- [ ] Fórmula financeira

## Fases

### Fase 1
Tasks (testes primeiro):
- [ ] teste de isolamento
- [ ] teste de cálculo (se couber)
- [ ] implementação

## Critérios de aceite
```
