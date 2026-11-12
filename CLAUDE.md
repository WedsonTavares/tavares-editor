# Tavares Editor

Painel local que produz os vídeos da Fábrica de Vídeos Dark de ponta a ponta. Roda no Windows do Wedson (pcprincipal, RTX 4070 Ti SUPER). Foi desenvolvido no Linux até 08/11/2026 e daí em diante também no próprio pcprincipal.

- Responda sempre em português do Brasil.
- Comece por `HANDOFF.md` (histórico) e `docs/decisoes.md` (decisões confirmadas). No Windows (pcprincipal), leia também `docs/continuar-no-windows.md`: ambiente, comandos, diferenças entre Linux e Windows e as pendências. A especificação está em `.scratch/tavares-editor/spec.md` e as tarefas em `.scratch/tavares-editor/issues/`.
- Regras do Wedson: perguntar antes de publicar, gastar dinheiro, apagar arquivos ou fazer algo sem volta. Nada roda sozinho nem liga com o Windows. O vídeo sai em 1080p, com NVENC em qualidade alta. Todo texto publicado passa pelo `humanizer`.
- Nunca derrubar nada enquanto alguma coisa está sendo feita (12/11): antes de fechar, matar ou reiniciar um processo (painel, servidor, navegador, ComfyUI, VoiceStudio, FFmpeg, Claude) ou instalar driver e programa, confira se há etapa rodando e o que vai junto. Liste os filhos do processo e nunca feche a árvore (`taskkill /T`): a janela do painel pode ser filha de um servidor velho. Havendo trabalho ou dependência, não feche: espere ou pergunte.
- Fluxo de desenvolvimento (mattpocock/skills): `to-tickets` → `implement` com `tdd` → `code-review`.

## Git

- No Linux: remote por SSH, `git@github.com:WedsonTavares/tavares-editor.git`; o `gh` de lá está logado em outra conta (`tavareswedson81-hub`), sem acesso, então use o `git`. No Windows: o `git push` normal, pelo Git Credential Manager (o mesmo login do botão Atualizar).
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
