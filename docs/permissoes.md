# Permissões

## Regra geral
Usuário só acessa seus próprios dados

## Exceções
- despesas compartilhadas

## Segurança
- sempre usar `request.user` (API do Django) e gravar no campo `usuario`
- nunca confiar em `usuario_id` / `user_id` vindo do cliente
- exclusão só lógica; mutações geram `RegistroAuditoria` (`docs/auditoria.md`)