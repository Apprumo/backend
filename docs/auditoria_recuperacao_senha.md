# Auditoria — recuperação e redefinição de senha

Escopo: backend (`apps/autenticacao`) + frontend (`apprumo/frontend`). Sem alteração de schema.

O token **não é JWT nem aleatório persistido**. É HMAC do `PasswordResetTokenGenerator` do Django (`SECRET_KEY` + estado do usuário + timestamp).

```text
/recuperar  →  POST /auth/recuperacao/  →  e-mail #token=
/recuperar/nova  →  tira o token da URL  →  POST /auth/recuperacao/confirmar/
```

---

## O que está adequado

| Tema | Situação |
|---|---|
| Criptografia do token | HMAC-SHA256; sem `SECRET_KEY` não dá para forjar |
| Vínculo à conta | Conta sai do `uid` + HMAC; o front **não** manda `usuario_id` |
| Persistência | Token não vai ao banco |
| Expiração | `PASSWORD_RESET_TIMEOUT = 1 hora`; `check_token` recusa fora da janela |
| Uso único efetivo | Pedido novo atualiza `last_login` e invalida links anteriores; senha nova também invalida |
| Hash da senha | Argon2; validadores Django no cadastro e no confirmar |
| Sessão JWT | Refresh vai à blacklist após o reset; access segue no máximo 15 min |
| Origem do link | `FRONTEND_URL` do ambiente, não o `Host` da request |
| Logs | Token não é gravado; só `id` do usuário |
| Front — armazenamento | Token só em memória no componente; JWT em `sessionStorage` (não é o token de reset) |
| Front — URL | Lê query **ou** `#token=`; `replaceUrl` tira da barra na hora |
| Referrer | `no-referrer` no `index.html` e header na Vercel (protege o Google Fonts) |
| Rate limit | 5 pedidos/h e 20 confirmações/h por IP (frouxo nos testes) |

---

## Achados residuais (depois do endurecimento)

### ALTO — enumeração de e-mail (decisão de produto)

- **Onde:** `RecuperacaoViewSet.create` — 404 se o e-mail não existe; 200+SMTP se existe.
- **Por quê:** permite descobrir contas cadastradas.
- **Cenário:** varrer e-mails e ver 404 vs 200.
- **Como deveria:** sempre 200 e a mesma mensagem; enviar e-mail só se existir, com tempo parecido.
- **Por que ficou:** o fluxo pedido foi avisar quando não há conta. Reverter só com OK explícito.

### MÉDIO — access JWT por até 15 min após o reset

- **Onde:** `invalidar_tokens` blacklist só `OutstandingToken` (refresh).
- **Risco:** `access` já emitido continua válido até expirar.
- **Como deveria:** TTL menor no reset ou blacklist de access, se o risco de token roubado importar.

### MÉDIO — `SECRET_KEY` de fallback no código

- **Onde:** `config/settings.py`.
- **Risco:** se produção usar o fallback do repo, o HMAC é forjável.
- **Como deveria:** recusar subir sem chave forte no host.

### BAIXO — UUID no próprio token

- **Onde:** `montar_token` (uid em Base64).
- **Risco:** quem já tem o link vê o `id` da conta (já consegue redefinir).
- **Como deveria:** uid opaco, só se privacidade do id no link for requisito.

### BAIXO — Google Fonts no `index.html`

- **Onde:** `frontend/src/index.html`.
- **Risco:** com `Referrer-Policy: no-referrer` o Referer não vaza o token. Ainda há dependência de terceiro.
- **Como deveria:** fonte self-hosted, se quiser eliminar a rede do Google.

---

## Frontend (o que foi visto)

| Peça | Arquivo | Nota |
|---|---|---|
| Pedido | `pagina-recuperar.ts` | Só e-mail; 404 da API aparece na tela |
| Nova senha | `pagina-recuperar-nova.ts` | Token em campo; não vai a `localStorage` |
| Extração | `token-url.ts` | Query ou `#token=` |
| Limpeza da URL | construtor da página | `replaceUrl` |
| Força da senha | `regras-senha.ts` + `bloquearCola` | Espelha UX; a API valida de novo |
| HTTP | `autenticacao.service.ts` | Body `token` + `nova_senha`; rota pública no interceptor |
| Sessão | `servico-auth.ts` | Só JWT, não o token de reset |
| Analytics Angular | `angular.json` | `analytics: false` |
| Terceiros | Google Fonts | Mitigado com `no-referrer` |

---

## Resumo

* Token: **OK**
* Expiração: **OK** (1 h)
* Uso único: **OK** (pedido novo e senha nova invalidam)
* Armazenamento: **OK**
* URL: **OK** (hash + limpeza + Referrer-Policy)
* Backend: **PROBLEMA residual** — enumeração 404 (produto)
* Frontend: **OK** no fluxo de reset (token não persistido)
* Senha: **OK** (Argon2 + validadores)
* Rate limiting: **OK** (ponto de partida por IP)
* E-mail: **OK** no host do link; **PROBLEMA residual** no 404

Nível: criptografia e o ciclo do token estão alinhados com o gerador do Django. O ponto aberto de produto é a **enumeração de e-mail**. HTTPS em produção continua sendo obrigação de deploy (`DJANGO_DEBUG=false`, TLS no host), não deste fluxo em si.
