# Permissões

## Regra geral
Usuário só acessa seus próprios dados

## Exceções
- despesas compartilhadas entre amigos (`docs/regras_negocio.md` §7):
  - só entre amizades aceitas;
  - o amigo vê só a despesa compartilhada: descrição, data, total, divisão, a própria parte e a situação de cada participante;
  - o amigo nunca vê a renda de ninguém (na divisão por renda, só as porcentagens), nem outras despesas, rendas ou saldos;
  - só quem lançou edita ou exclui; o amigo só reconhece, não reconhece ou registra/vê acertos.
- amizade: cada lado vê só nome e e-mail do outro.

## Segurança
- sempre usar `request.user` (API do Django) e gravar no campo `usuario`
- nunca confiar em `usuario_id` / `user_id` vindo do cliente
- amigo informado no payload é validado contra as amizades aceitas do `request.user`
- pedido de amizade não revela se o e-mail tem conta
- exclusão só lógica (`docs/auditoria.md`)
