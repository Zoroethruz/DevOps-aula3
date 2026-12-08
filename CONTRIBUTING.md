# Contribuição

## Estratégia de branches

Este projeto utiliza uma estratégia Trunk-Based simplificada:

- `main` é a branch principal e deve permanecer estável.
- Alterações devem ser feitas em branches curtas.
- Exemplos: `feat/nova-funcionalidade`, `fix/corrige-reserva`, `infra/marco1`.
- O merge na `main` deve ser realizado por Pull Request.
- O Pull Request só deve ser aprovado quando o CI estiver verde.

## Padrão de commits

Utilizamos Conventional Commits:

- `feat:` nova funcionalidade
- `fix:` correção
- `test:` testes
- `docs:` documentação
- `refactor:` refatoração
- `chore:` manutenção e infraestrutura

Exemplo:

```bash
git commit -m "chore: adiciona Docker e pipeline de CI"
```


## Verificações de segurança no Pull Request

Além do CI, todo Pull Request executa o workflow `DevSecOps`: testes, SAST (Bandit), `pip-audit`, Trivy (dependências, segredos e Dockerfile) e scan da imagem. O PR só deve ser aprovado com o check **Security gate** verde.

- Nunca commite `.env` ou qualquer credencial; use o `.env.example` como modelo e os Secrets do GitHub no CI/CD.
- Ao atualizar uma dependência, fixe a versão exata em `requirements.txt`.
- Para aceitar conscientemente uma CVE sem correção, registre-a em `.trivyignore` com justificativa e cite-a na análise de riscos do README.
