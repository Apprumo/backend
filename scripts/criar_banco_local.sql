-- Desenvolvimento local (sem Docker). Senha igual à do .env.example.
-- Rodar como superusuário: sudo -u postgres psql -f scripts/criar_banco_local.sql

SELECT 'CREATE ROLE apprumo LOGIN PASSWORD ''apprumo'''
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'apprumo')\gexec

SELECT 'CREATE DATABASE apprumo OWNER apprumo'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'apprumo')\gexec

GRANT ALL PRIVILEGES ON DATABASE apprumo TO apprumo;
