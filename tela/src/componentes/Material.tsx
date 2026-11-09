import { CircleCheck, FolderOpen, LoaderCircle, Upload } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { abrirPasta, api, mensagemDeErro, token, type MaterialDoVideo, type Video } from "../api/cliente";
import { useAoVivo } from "../aoVivo";

/** Os cinco tipos do material (decisão Q38), na ordem da tela. O que cada campo aceita vem da API (servidor/material.py). */
const TIPOS = [
  { tipo: "gravacoes", nome: "Gravações", dica: "câmera e tela" },
  { tipo: "audios", nome: "Áudios", dica: "narração e falas" },
  { tipo: "fotos", nome: "Fotos", dica: "imagens paradas" },
  { tipo: "musicas", nome: "Músicas", dica: "trilha do vídeo" },
  { tipo: "outros", nome: "Outros", dica: "o que não for dos tipos acima" },
] as const;
type Tipo = (typeof TIPOS)[number]["tipo"];

/** Manda um arquivo em streaming (sem formulário), com o andamento. Devolve o erro em português, ou null. */
function enviarArquivo(videoId: number, tipo: Tipo, arquivo: File, aoAndar: (fracao: number) => void): Promise<string | null> {
  return new Promise((pronto) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", `/api/videos/${videoId}/material/${tipo}/${encodeURIComponent(arquivo.name)}`);
    xhr.setRequestHeader("X-Tavares-Token", token);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) aoAndar(e.loaded / e.total); };
    xhr.onload = () => {
      if (xhr.status === 201) { pronto(null); return; }
      try { pronto(`${arquivo.name}: ${JSON.parse(xhr.responseText).detail}`); } catch { pronto(`${arquivo.name}: o envio falhou (${xhr.status}).`); }
    };
    xhr.onerror = () => pronto(`${arquivo.name}: o envio caiu no meio. O painel está aberto? Mande de novo.`);
    xhr.send(arquivo);
  });
}

/** 119,6 s vira "2:00", e não "1:60": arredonda antes de separar os minutos. */
const duracao = (s?: number | null) => {
  if (s == null) return "";
  const total = Math.round(s);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
};

/** Aba Material do vídeo feito com o meu material (tarefa 20): um campo de arrastar por tipo, a lista do que já está
 *  na pasta (inclusive o que foi posto pelo Explorer) e o que a etapa 6M mediu. */
export function MaterialDoVideo({ video }: { video: Video }) {
  const [material, setMaterial] = useState<MaterialDoVideo | null>(null);
  const [enviando, setEnviando] = useState<{ id: number; nome: string; fracao: number }[]>([]);
  const proximo = useRef(0);  // cada envio tem o seu número: dois "fala.wav" em campos diferentes não se misturam
  const [erros, setErros] = useState<string[]>([]);
  const [sobre, setSobre] = useState<Tipo | null>(null);
  const escolher = useRef<Partial<Record<Tipo, HTMLInputElement | null>>>({});
  const carregar = useCallback(async () => {
    const { data, error } = await api.GET("/api/videos/{video_id}/material", { params: { path: { video_id: video.id } } });
    if (error) setErros([mensagemDeErro(error)]); else setMaterial(data);
  }, [video.id]);
  useEffect(() => { setErros([]); carregar(); }, [carregar]);
  useAoVivo(["etapa"], (e) => { if (e.dados.alvo_tipo === "video" && e.dados.alvo_id === video.id) carregar(); });
  // o que foi posto pelo Explorer ("Abrir pasta") aparece quando a janela do painel volta a ter o foco
  useEffect(() => {
    const aoVoltar = () => { if (document.visibilityState === "visible") carregar(); };
    window.addEventListener("focus", aoVoltar);
    document.addEventListener("visibilitychange", aoVoltar);
    return () => { window.removeEventListener("focus", aoVoltar); document.removeEventListener("visibilitychange", aoVoltar); };
  }, [carregar]);

  const enviar = async (tipo: Tipo, arquivos: FileList | null) => {
    const lista = Array.from(arquivos ?? []);
    if (!lista.length) return;
    if (!enviando.length) setErros([]);  // um lote novo limpa os erros antigos, mas não os de outro lote ainda chegando
    for (const arquivo of lista) {  // um de cada vez: o disco e a rede não se dividem
      const id = ++proximo.current;
      setEnviando((e) => [...e, { id, nome: arquivo.name, fracao: 0 }]);
      const erro = await enviarArquivo(video.id, tipo, arquivo, (fracao) =>
        setEnviando((e) => e.map((x) => (x.id === id ? { ...x, fracao } : x))));
      setEnviando((e) => e.filter((x) => x.id !== id));
      if (erro) setErros((e) => [...e, erro]);
      carregar();
    }
  };

  const abrirAPasta = async () => {
    const erro = material && await abrirPasta(material.pasta);
    if (erro) setErros([erro]);
  };

  const itens = material?.itens ?? [];
  return (
    <div className="area-corpo material">
      <div className="linha material-topo">
        <p className="dica">
          Arraste cada arquivo no campo do tipo dele, ou ponha direto na pasta pelo Explorer. Depois, rode a etapa 6M (Material),
          no Inspetor: ela mede tudo e transcreve as falas com o tempo de cada palavra.
        </p>
        <button type="button" className="botao" onClick={abrirAPasta} disabled={!material}><FolderOpen size={14} /> Abrir pasta</button>
      </div>
      {material?.compartilhado && (
        <p className="dica">Este corte vertical usa o material do vídeo de origem: os arquivos abaixo são de lá. Para mandar mais,
          abra o vídeo de origem.</p>
      )}
      {!material?.compartilhado && <div className="material-zonas">
        {TIPOS.map((t) => {
          const quantos = itens.filter((i) => i.tipo === t.tipo).length;
          const aceita = material?.aceita[t.tipo] ?? [];
          return (
            <div key={t.tipo} role="button" tabIndex={0} aria-label={`Enviar ${t.nome}`}
                 className={sobre === t.tipo ? "zona sobre" : "zona"}
                 onClick={() => escolher.current[t.tipo]?.click()}
                 onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolher.current[t.tipo]?.click(); } }}
                 onDragOver={(e) => { e.preventDefault(); setSobre(t.tipo); }}
                 onDragLeave={() => setSobre(null)}
                 onDrop={(e) => { e.preventDefault(); setSobre(null); enviar(t.tipo, e.dataTransfer.files); }}>
              <Upload size={16} />
              <strong>{t.nome}{quantos ? ` (${quantos})` : ""}</strong>
              <span className="dica">{t.dica}{aceita.length ? ` (${aceita.slice(0, 4).join(", ")}…)` : ""}</span>
              <input type="file" multiple hidden accept={aceita.join(",") || undefined} ref={(el) => { escolher.current[t.tipo] = el; }}
                     onChange={(e) => { enviar(t.tipo, e.target.files); e.target.value = ""; }} />
            </div>
          );
        })}
      </div>}
      {enviando.map((e) => (
        <p key={e.id} className="dica"><LoaderCircle size={12} className="girando" /> Enviando {e.nome}: {Math.round(e.fracao * 100)}%</p>
      ))}
      {erros.map((e) => <p key={e} className="erro-texto">{e}</p>)}
      {itens.length > 0 && (
        <table className="tabela">
          <thead><tr><th>Tipo</th><th>Arquivo</th><th className="numeros">Duração</th><th>Medidas</th><th>Fala</th></tr></thead>
          <tbody>
            {itens.map((i) => (
              <tr key={`${i.tipo}/${i.nome}`}>
                <td>{TIPOS.find((t) => t.tipo === i.tipo)?.nome ?? i.tipo}</td>
                <td title={i.nome}>{i.nome}</td>
                <td className="numeros">{duracao(i.duracao)}</td>
                <td>{!i.medido ? <span className="dica">a medir na 6M</span> : i.largura ? `${i.largura}x${i.altura}` : i.tem_som ? "só som" : ""}</td>
                <td>{i.fala ? <span className="estado estado-concluida"><CircleCheck size={11} /> {i.palavras} palavras</span> : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
