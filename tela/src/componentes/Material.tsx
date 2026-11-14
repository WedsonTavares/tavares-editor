import { CircleCheck, CircleX, ExternalLink, FolderInput, FolderOpen, FolderDown, LoaderCircle, Upload } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { abrirPasta, api, mensagemDeErro, token, type ListaDaFicha, type MaterialDoVideo, type Video } from "../api/cliente";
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

const BIBLIOTECA_DE_AUDIO = "https://www.youtube.com/audiolibrary";

/** Onde pegar o que falta (tarefa 40), pelo tipo: a ficha diz o que é; aqui, de onde vem e em que campo soltar. */
function ondePegar(tipo: string): { texto: string; link?: string } {
  const campo = TIPOS.find((t) => t.tipo === tipo)?.nome ?? "Outros";
  switch (tipo) {
    case "musicas": return { texto: `Baixe na Biblioteca de áudio do YouTube Studio (grátis e sem reivindicação) e solte no campo ${campo}, logo abaixo.`, link: BIBLIOTECA_DE_AUDIO };
    case "audios": return { texto: `Gere no VoiceStudio com a voz do canal (o texto está na ficha), salve com este nome e solte no campo ${campo}.` };
    case "gravacoes": return { texto: `Grave no jogo, em 1080p ou mais, salve com este nome e solte no campo ${campo}.` };
    case "fotos": return { texto: `A ficha costuma trazer pronta. Se não veio, faça a imagem, salve com este nome e solte no campo ${campo}.` };
    default: return { texto: `Solte no campo ${campo}.` };
  }
}

/** A lista do que a ficha pede (tarefa 40): o que já está aqui, o que falta, onde pegar e o próximo passo. Só aparece
 *  no vídeo que tem ficha (pauta.md com as tabelas de arquivos); o resto da aba fica como era. */
function OQueAFichaPede({ ficha, aoTrazer }: { ficha: ListaDaFicha; aoTrazer: () => Promise<void> }) {
  const [trazendo, setTrazendo] = useState(false);
  if (!ficha.itens.length) return null;
  return (
    <section className="ficha-lista" aria-label="O que a ficha pede">
      <div className="linha">
        <h4>O que a ficha pede · {ficha.falta ? `falta${ficha.falta > 1 ? "m" : ""} ${ficha.falta} de ${ficha.itens.length}` : "tudo pronto"}</h4>
        {ficha.na_ficha > 0 && (
          <button type="button" className="botao principal" disabled={trazendo}
                  onClick={async () => { setTrazendo(true); await aoTrazer(); setTrazendo(false); }}
                  title="O que você pôs na pasta da ficha depois de criar o vídeo">
            {trazendo ? <LoaderCircle size={14} className="girando" /> : <FolderDown size={14} />} Trazer da ficha ({ficha.na_ficha})
          </button>
        )}
      </div>
      <p className={ficha.falta ? "dica" : "dica sucesso-texto"}>
        {ficha.falta
          ? "Cada ✗ é um arquivo que a ficha pede e ainda não está aqui. A decupagem (7M) usa o nome para saber o que é cada um, então salve com o nome da lista."
          : "Tudo o que a ficha pede já está aqui. Próximo: rodar a 6M (Material), na aba Etapas, à direita. Ela mede cada arquivo para a montagem."}
      </p>
      <ul>
        {ficha.itens.map((i) => {
          const onde = ondePegar(i.tipo);
          return (
            <li key={`${i.tipo}/${i.nome}`} className={i.tem ? "tem" : "falta"}>
              {i.tem ? <CircleCheck size={15} /> : <CircleX size={15} />}
              <div>
                <strong>{i.qualquer ? i.nome.replace(/^\((.*)\)(\.\w+)$/, "$1 ($2)") : i.nome}</strong>
                <span className="dica"> · {TIPOS.find((t) => t.tipo === i.tipo)?.nome ?? i.tipo}: {i.descricao}</span>
                {!i.tem && (i.na_ficha
                  ? <p className="dica">Já está na pasta da ficha: clique em "Trazer da ficha".</p>
                  : <p className="dica">Onde pegar: {onde.texto} {onde.link && <a href={onde.link} target="_blank" rel="noreferrer">Abrir a Biblioteca de áudio <ExternalLink size={11} /></a>}</p>)}
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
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
  const [ficha, setFicha] = useState<ListaDaFicha | null>(null);  // tarefa 40: o que a ficha do vídeo pede
  const [enviando, setEnviando] = useState<{ id: number; nome: string; fracao: number }[]>([]);
  const proximo = useRef(0);  // cada envio tem o seu número: dois "fala.wav" em campos diferentes não se misturam
  const [erros, setErros] = useState<string[]>([]);
  const [sobre, setSobre] = useState<Tipo | null>(null);
  const escolher = useRef<Partial<Record<Tipo, HTMLInputElement | null>>>({});
  const carregar = useCallback(async () => {
    const [{ data, error }, { data: daFicha }] = await Promise.all([
      api.GET("/api/videos/{video_id}/material", { params: { path: { video_id: video.id } } }),
      api.GET("/api/videos/{video_id}/ficha", { params: { path: { video_id: video.id } } }),
    ]);
    if (error) setErros([mensagemDeErro(error)]); else setMaterial(data);
    setFicha(daFicha ?? null);
  }, [video.id]);
  const trazerDaFicha = async () => {
    const { error } = await api.POST("/api/videos/{video_id}/ficha/trazer", { params: { path: { video_id: video.id } } });
    if (error) setErros([mensagemDeErro(error)]);
    await carregar();
  };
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

  // tarefa 113: o material numa pasta só. A janela de pastas escolhe; o painel separa cada arquivo no seu campo
  const [trazendoPasta, setTrazendoPasta] = useState(false);
  const [daPasta, setDaPasta] = useState("");
  const escolherAPasta = async () => {
    setErros([]); setDaPasta("");
    const { data: escolha } = await api.POST("/api/sistema/escolher-pasta", { body: { sugestao: null } });
    if (!escolha?.pasta) return;
    setTrazendoPasta(true);
    const { data, error } = await api.POST("/api/videos/{video_id}/material/pasta", {
      params: { path: { video_id: video.id } }, body: { pasta: escolha.pasta } });
    setTrazendoPasta(false);
    if (error || !data) { setErros([mensagemDeErro(error)]); return; }
    const partes = [`${data.vieram.length} arquivo(s) separados nos campos`];
    if (data.ja_estavam.length) partes.push(`${data.ja_estavam.length} já estavam aqui`);
    if (data.ignorados.length) partes.push(`ficaram de fora (não são vídeo, áudio, foto nem legenda): ${data.ignorados.slice(0, 4).join(", ")}${data.ignorados.length > 4 ? "…" : ""}`);
    setDaPasta(`${partes.join("; ")}.${data.na_fila ? " A 6M (Material) entrou na fila: se a fila estiver pausada, clique em Retomar." : ""}`);
    carregar();
  };

  const abrirAPasta = async () => {
    const erro = material && await abrirPasta(material.pasta);
    if (erro) setErros([erro]);
  };

  const itens = material?.itens ?? [];
  return (
    <div className="area-corpo material">
      {!material?.compartilhado && (
        <div className="linha material-topo">
          <button type="button" className="botao principal" onClick={escolherAPasta} disabled={!material || trazendoPasta}
                  title="Escolha a pasta com tudo do vídeo: o painel separa cada arquivo no campo dele, sem copiar">
            {trazendoPasta ? <LoaderCircle size={14} className="girando" /> : <FolderInput size={14} />} Escolher a pasta do material
          </button>
          <p className="dica">Uma pasta só, com tudo do vídeo: a gameplay em video_jogo, a câmera em video_apresentadora, a voz em
            audio_voz, as imagens em fotos_e_prints, a trilha em musica e os sons em efeitos_sonoros (ou tudo solto: o painel
            separa pela extensão). Nada é copiado, e a 6M já entra na fila.</p>
        </div>
      )}
      {daPasta && <p className="dica sucesso-texto">{daPasta}</p>}
      <div className="linha material-topo">
        <p className="dica">
          Ou arraste cada arquivo no campo do tipo dele, ou ponha direto na pasta pelo Explorer. Depois, rode a etapa 6M (Material),
          no Inspetor: ela mede tudo e transcreve as falas com o tempo de cada palavra.
        </p>
        <button type="button" className="botao" onClick={abrirAPasta} disabled={!material}><FolderOpen size={14} /> Abrir pasta</button>
      </div>
      {ficha && <OQueAFichaPede ficha={ficha} aoTrazer={trazerDaFicha} />}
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
