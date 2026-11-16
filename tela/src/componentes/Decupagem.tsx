import { Play, Scissors, Smartphone } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, mensagemDeErro, urlDeMidia, type Decupagem, type MaterialDoVideo, type Video } from "../api/cliente";

type OpcoesDoMaterial = MaterialDoVideo["opcoes"];
import { useAoVivo } from "../aoVivo";
import { NOME_DO_FORMATO, tempo } from "./Basicos";
import { VersaoEmIngles } from "./VersaoEmIngles";


/** O endereço do arquivo do material, com o pedaço a tocar (o navegador para sozinho no fim do "#t="). */
function urlDoTrecho(videoId: number, arquivo: string, inicio?: number, fim?: number | null) {
  const [tipo, ...resto] = arquivo.split("/");
  const url = urlDeMidia(`/api/videos/${videoId}/material/${tipo}/${encodeURIComponent(resto.join("/"))}`);
  return inicio == null ? url : `${url}#t=${inicio},${fim ?? ""}`;
}

/** Aba Decupagem do vídeo feito com o meu material (tarefa 22): o roteiro de edição que a 7M propôs, trecho por trecho,
 *  com o que é dito em cada um, o que saiu e por quê, e os cortes verticais. Cada trecho toca no arquivo original. */
export function DecupagemDoVideo({ video }: { video: Video }) {
  const [decupagem, setDecupagem] = useState<Decupagem | null>(null);
  const [opcoes, setOpcoes] = useState<OpcoesDoMaterial | null>(null);
  const [aviso, setAviso] = useState("");
  const [tocando, setTocando] = useState<{ url: string; foto: boolean; vez: number } | null>(null);
  const [naoToca, setNaoToca] = useState(false);
  const [pedido, setPedido] = useState("");
  const carregar = useCallback(async () => {
    const [{ data, error, response }, material] = await Promise.all([
      api.GET("/api/videos/{video_id}/decupagem", { params: { path: { video_id: video.id } } }),
      api.GET("/api/videos/{video_id}/material", { params: { path: { video_id: video.id } } }),
    ]);
    setDecupagem(data ?? null);
    setOpcoes(material.data?.opcoes ?? null);
    setAviso(error && response.status !== 404 ? mensagemDeErro(error) : "");
  }, [video.id]);
  useEffect(() => { setTocando(null); setPedido(""); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });

  /** A caixa dos cortes verticais (Q41: "na decupagem"). Marcada depois de a 7M rodar, oferece refazer só com isso. */
  const mudarCortesVerticais = async (cortes_verticais: boolean) => {
    const { error } = await api.PUT("/api/videos/{video_id}/material/opcoes", { params: { path: { video_id: video.id } }, body: { cortes_verticais } });
    if (error) { setAviso(mensagemDeErro(error)); return; }
    setPedido(decupagem ? (cortes_verticais ? "Marque também os cortes verticais filhos." : "Tire os cortes verticais.") : "");
    carregar();
  };
  const refazerComIsso = async () => {
    const { data: etapas } = await api.GET("/api/videos/{video_id}/etapas", { params: { path: { video_id: video.id } } });
    const decup = etapas?.find((e) => e.chave === "decupagem");
    if (!decup) return;
    const { error } = await api.POST("/api/videos/{video_id}/conversa", { params: { path: { video_id: video.id } }, body: { texto: pedido, etapa_id: decup.id } });
    if (error) setAviso(mensagemDeErro(error)); else setPedido("");
  };
  const caixa = opcoes?.pode_cortes_verticais && (
    <div className="linha">
      <label className="dica opcao-material">
        <input type="checkbox" checked={opcoes.cortes_verticais} onChange={(e) => mudarCortesVerticais(e.target.checked)} />
        Tirar também cortes verticais: a decupagem marca os trechos que viram vídeos verticais filhos.
      </label>
      {pedido && <button type="button" className="botao" onClick={refazerComIsso}>Refazer a decupagem com isso</button>}
    </div>
  );

  if (!decupagem) {
    return (
      <div className="area-corpo decupagem">
        {caixa}
        <div className="vazio">
          <Scissors size={40} />
          <span>{aviso || "A decupagem aparece aqui quando a etapa 7M rodar: os trechos que ficam, o que sai e por quê."}</span>
        </div>
      </div>
    );
  }
  const tocar = (arquivo: string, tipo: string, inicio?: number, fim?: number | null) => {
    setNaoToca(false);  // clicar de novo no mesmo trecho toca de novo: a "vez" muda a chave do player
    setTocando((t) => ({ url: urlDoTrecho(video.id, arquivo, tipo === "foto" ? undefined : inicio, fim), foto: tipo === "foto",
                         vez: (t?.vez ?? 0) + 1 }));
  };

  return (
    <div className="area-corpo decupagem">
      <p className="dica">
        {decupagem.trechos.length} trechos, {tempo(decupagem.total)} no total, {NOME_DO_FORMATO[decupagem.formato as "vertical" | "longo"]}.
        Aprove na etapa 7M (Inspetor) ou peça correção na Conversa, dizendo o trecho.
      </p>
      <p className="dica">
        Legenda: <strong>{decupagem.legenda}</strong>. Para trocar só neste vídeo, peça na Conversa ("Pedir correção" na Decupagem),
        por exemplo "legenda verde, uma palavra por vez": o resto fica como está.
      </p>
      {caixa}
      {aviso && <p className="erro-texto">{aviso}</p>}
      <VersaoEmIngles video={video} onde="decupagem" />{/* tarefa 119: o lado a lado da adaptação, só na versão */}
      {tocando && (
        <div className="decupagem-player">
          {tocando.foto ? <img key={tocando.vez} src={tocando.url} alt="Foto do trecho" />
            : <video key={`${tocando.url}-${tocando.vez}`} src={tocando.url} controls autoPlay onError={() => setNaoToca(true)} />}
          {naoToca && (
            <p className="dica">O navegador não toca este formato (.mov da câmera, .mts, .avi e outros). Use "Abrir pasta" na aba
              Material e abra o arquivo no player do Windows.</p>
          )}
        </div>
      )}
      <ol className="decupagem-trechos">
        {decupagem.trechos.map((t) => (
          <li key={t.id}>
            <div className="linha">
              <span className="numero numeros">{t.id}</span>
              <span className="decupagem-arquivo" title={t.arquivo}>{t.arquivo}</span>
              <span className="dica numeros">
                {t.tipo === "foto" ? `foto, ${tempo(t.duracao)}` : `${tempo(t.inicio)} a ${tempo(t.fim ?? t.inicio)} (${tempo(t.duracao)})`}
              </span>
              <button type="button" className="botao" onClick={() => tocar(t.arquivo, t.tipo, t.inicio, t.fim)}>
                <Play size={13} /> {t.tipo === "foto" ? "Ver" : "Tocar"}
              </button>
            </div>
            {t.texto && <p className="decupagem-fala">“{t.texto}”</p>}
            {(t.motivo || t.apoios.length > 0 || t.zooms > 0) && (
              <p className="dica">
                {t.motivo}
                {t.apoios.length > 0 && ` · apoio: ${t.apoios.join(", ")}`}
                {t.zooms > 0 && ` · ${t.zooms} zoom${t.zooms > 1 ? "s" : ""}`}
              </p>
            )}
          </li>
        ))}
      </ol>
      {decupagem.cortes.length > 0 && (
        <section>
          <h4><Scissors size={13} /> O que saiu</h4>
          <ul className="decupagem-cortes">
            {decupagem.cortes.map((c, i) => (
              <li key={i}>
                <button type="button" className="botao" onClick={() => tocar(c.arquivo, "video", c.inicio, c.fim)} title="Ouvir o que saiu">
                  <Play size={12} />
                </button>
                <span className="numeros">{c.arquivo}, {tempo(c.inicio)} a {tempo(c.fim)}</span>
                <span className="dica">{c.motivo}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {decupagem.verticais.length > 0 && (
        <section>
          <h4><Smartphone size={13} /> Cortes verticais</h4>
          <ul className="decupagem-cortes">
            {decupagem.verticais.map((v) => (
              <li key={v.id}><span className="numero numeros">{v.id}</span> {v.titulo} <span className="dica">({v.trechos.join(", ")})</span></li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
