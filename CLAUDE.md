# Tavares Editor

Painel local que produz os vídeos da Fábrica de Vídeos Dark de ponta a ponta. Roda no Windows do Wedson (pcprincipal, RTX 4070 Ti SUPER) e é desenvolvido no Linux.

- Responda sempre em português do Brasil.
- Comece por `HANDOFF.md` (histórico) e `docs/decisoes.md` (decisões confirmadas). A especificação está em `.scratch/tavares-editor/spec.md` e as tarefas em `.scratch/tavares-editor/issues/`.
- Regras do Wedson: perguntar antes de publicar, gastar dinheiro, apagar arquivos ou fazer algo sem volta. Nada roda sozinho nem liga com o Windows. O vídeo sai em 1080p, com NVENC em qualidade alta. Todo texto publicado passa pelo `humanizer`.
- Fluxo de desenvolvimento (mattpocock/skills): `to-tickets` → `implement` com `tdd` → `code-review`.

## Git

- Remote por SSH: `git@github.com:WedsonTavares/tavares-editor.git`. O `gh` desta máquina está logado em outra conta (`tavareswedson81-hub`), sem acesso; use o `git`.
- Commits sem a linha de coautor.
- Confirmar com o Wedson antes de cada push.

## Segurança

- Nunca commitar chaves, logins, bancos ou dados de perfil. O `.gitignore` cobre `dados/`, `.env`, `estudio/` e os bancos SQLite.
- A trava `.githooks/pre-commit` procura chaves e tokens antes de cada commit. Ela é ligada com `git config core.hooksPath .githooks`, uma vez por clone.

## Agent skills

### Issue tracker

Especificação e tarefas como arquivos markdown em `.scratch/`, versionados junto com o código. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: `GLOSSARY.md` e `docs/adr/` na raiz, criados quando os termos forem decididos. See `docs/agents/domain.md`.
