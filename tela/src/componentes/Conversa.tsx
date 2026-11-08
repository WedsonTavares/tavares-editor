import { LoaderCircle, SendHorizontal, Wrench } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, mensagemDeErro, type Conversa } from "../api/cliente";
import { useAoVivo } from "../aoVivo";
import { FormularioDePerguntas } from "./Perguntas";

type ItemDaConversa = "videos" | "canais";
const TAMANHO_MAXIMO = 4000;  // o mesmo de servidor/mensagens.py

const hora = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";

function rotulo(m: Conversa["mensagens"][number]): string {
  const quem = m.quem === "voce" ? "Você" : "Claude";
  const sobre = m.etapa ? ` em ${m.etapa}` : "";
  if (m.tipo === "pedido") return `${quem} · pedido de correção${sobre}`;
  if (m.tipo === "perguntas") return `${quem} · perguntou${sobre}`;
  if (m.tipo === "respostas") return `${quem} · respostas${sobre}`;
  return quem;
}

async function lerConversa(item: ItemDaConversa, id: number) {
  return item === "videos"
    ? api.GET("/api/videos/{video_id}/conversa", { params: { path: { video_id: id } } })
    : api.GET("/api/canais/{canal_id}/conversa", { params: { path: { canal_id: id } } });
}

async function mandarNaConversa(item: ItemDaConversa, id: number, texto: string, etapaId?: number) {
  const body = etapaId === undefined ? { texto } : { texto, etapa_id: etapaId };
  return item === "videos"
    ? api.POST("/api/videos/{video_id}/conversa", { params: { path: { video_id: id } }, body })
    : api.POST("/api/canais/{canal_id}/conversa", { params: { path: { canal_id: id } }, body });
}

/** A Conversa do vídeo ou do canal (tarefa 26): perguntar ao Claude, pedir correção numa etapa e ver as perguntas
 *  que ele fez no meio de uma etapa, com as suas respostas. */
export function ConversaDoItem({ item, id }: { item: ItemDaConversa; id: number }) {
  const [conversa, setConversa] = useState<Conversa | null>(null);
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [etapaDoPedido, setEtapaDoPedido] = useState<number | null>(null);
  const fim = useRef<HTMLDivElement>(null);
  const atual = useRef(`${item}-${id}`);
  atual.current = `${item}-${id}`;

  const carregar = useCallback(async () => {
    const pedido = `${item}-${id}`;
    const { data } = await lerConversa(item, id);
    if (data && atual.current === pedido) setConversa(data);  // resposta atrasada de outro item não entra
  }, [item, id]);
  useEffect(() => { setConversa(null); setTexto(""); setErro(""); setEtapaDoPedido(null); carregar(); }, [carregar]);
  useAoVivo(["conversa"], (e) => { if (e.dados.alvo === item && e.dados.id === id) carregar(); });
  useAoVivo(["etapa"], (e) => {  // as etapas deste vídeo, ou as do canal (3 a 5)
    if (e.dados.alvo_tipo === (item === "videos" ? "video" : "canal") && e.dados.alvo_id === id) carregar();
  });

  const quantas = conversa?.mensagens.length ?? 0;
  useEffect(() => { fim.current?.scrollIntoView({ block: "end" }); }, [quantas, conversa?.respondendo]);

  const esperando = conversa?.etapa_esperando, perguntando = conversa?.etapa_perguntando;
  // as perguntas que esperam resposta viram o formulário ali mesmo, no balão em que o Claude perguntou (tarefa 29)
  const balaoDasPerguntas = perguntando
    ? (conversa?.mensagens ?? []).map((m, i) => (m.tipo === "perguntas" && m.etapa === perguntando.nome ? i : -1)).reduce((a, b) => Math.max(a, b), -1)
    : -1;
  const formulario = perguntando && (
    <div className="mensagem de-claude perguntas-no-chat">
      <span className="mensagem-quem">Claude · esperando a sua resposta em {perguntando.nome}</span>
      <FormularioDePerguntas etapa={perguntando} aoResponder={carregar} />
    </div>
  );
  const corrigiveis = conversa?.corrigiveis ?? [];
  // a escolha do "Pedir correção": a que você marcou, senão a que espera aprovação, senão a última feita
  const escolhida = corrigiveis.find((e) => e.id === etapaDoPedido) ?? esperando ?? corrigiveis[corrigiveis.length - 1];
  const claudeOcupado = !!conversa?.ocupada;

  const mandar = async (comoPedido: boolean) => {
    const t = texto.trim();
    if (!t || enviando || (comoPedido ? !escolhida : claudeOcupado)) return;
    setEnviando(true); setErro("");
    const { error } = await mandarNaConversa(item, id, t, comoPedido ? escolhida?.id : undefined);
    setEnviando(false);
    if (error) { setErro(mensagemDeErro(error)); return; }
    setTexto("");
    carregar();
  };

  return (
    <div className="conversa">
      <div className="conversa-mensagens" aria-live="polite">
        {quantas === 0 && !perguntando && (
          <p className="dica conversa-vazia">
            {item === "videos"
              ? "Pergunte qualquer coisa sobre este vídeo: por que o gancho, de onde veio um número, o que melhorar. O Claude lê os arquivos do vídeo e do canal e responde, sem mudar nada. Para mudar, use Pedir correção: a etapa escolhida roda de novo, já com o seu pedido."
              : "Pergunte sobre o canal: pautas, a skill do canal, o que deu certo nos vídeos. O Claude lê os arquivos da pasta do canal e responde, sem mudar nada."}
          </p>
        )}
        {conversa?.mensagens.map((m, i) => i === balaoDasPerguntas ? <div key={i}>{formulario}</div> : (
          <div key={i} className={`mensagem de-${m.quem}`}>
            {m.quem !== "painel" && <span className="mensagem-quem">{rotulo(m)} · {hora(m.em)}</span>}
            <p>{m.texto}</p>
          </div>
        ))}
        {balaoDasPerguntas < 0 && formulario}
        {conversa?.respondendo && (
          <div className="mensagem de-claude pensando"><LoaderCircle size={14} className="girando" /> O Claude está lendo os arquivos…</div>
        )}
        <div ref={fim} />
      </div>
      <form className="conversa-escrever" onSubmit={(e) => { e.preventDefault(); mandar(false); }}>
        {esperando && (
          <p className="dica"><strong>{esperando.nome}</strong> está esperando a sua aprovação. Pedir correção faz o Claude refazer com o seu pedido; Perguntar só tira a dúvida, sem mudar nada.</p>
        )}
        {escolhida && escolhida.estado !== "esperando_aprovacao" && (
          <p className="dica">Pedir correção em {escolhida.nome} guarda a versão atual em versoes/ e deixa as etapas seguintes para rodar de novo.</p>
        )}
        {claudeOcupado && !conversa?.respondendo && <p className="dica">O Claude está respondendo outra conversa. Espere para perguntar.</p>}
        {erro && <p className="erro-texto">{erro}</p>}
        <textarea className="entrada area-texto" rows={3} value={texto} maxLength={TAMANHO_MAXIMO}
                  placeholder={perguntando ? "Responda às perguntas do Claude logo acima. Aqui, escreva outra coisa…"
                    : esperando ? `Uma dúvida, ou o que mudar em ${esperando.nome}…` : "Escreva para o Claude…"}
                  aria-label="Mensagem para o Claude" onChange={(e) => setTexto(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); mandar(false); } }} />
        <div className="conversa-acoes">
          {corrigiveis.length > 0 && (
            <>
              <select className="entrada" aria-label="Etapa da correção" value={escolhida?.id ?? ""}
                      onChange={(e) => setEtapaDoPedido(Number(e.target.value))}>
                {corrigiveis.map((e) => <option key={e.id} value={e.id}>{e.numero}. {e.nome}</option>)}
              </select>
              <button type="button" className="botao" disabled={!texto.trim() || enviando || !escolhida}
                      onClick={() => mandar(true)} title="A etapa escolhida roda de novo, já com o seu pedido">
                <Wrench size={14} /> Pedir correção
              </button>
            </>
          )}
          <button type="submit" className="botao principal" disabled={!texto.trim() || enviando || claudeOcupado} title="Perguntar (Ctrl+Enter)">
            <SendHorizontal size={14} /> Perguntar
          </button>
        </div>
      </form>
    </div>
  );
}
