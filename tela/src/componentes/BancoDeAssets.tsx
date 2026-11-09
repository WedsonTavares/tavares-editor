import { Check, Music, Pencil, Search, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api, doisDigitos, mensagemDeErro, urlDeMidia, type Perfil } from "../api/cliente";
import type { components } from "../api/schema";
import { Janela } from "./Basicos";

type Asset = components["schemas"]["AssetDoBanco"];
const TIPOS = [{ tipo: "", nome: "Tudo" }, { tipo: "imagem", nome: "Imagens" }, { tipo: "foto", nome: "Fotos" }, { tipo: "musica", nome: "Músicas" }];

/** Tarefa 25: o banco de assets do perfil, compartilhado entre os canais. Entra o que uma montagem usou (as imagens do
 *  documentário, com a licença do Wikimedia, as fotos e músicas do seu material e a música do canal); o quadro-chave e o
 *  ajuste do documentário reaproveitam daqui antes de baixar. As etiquetas, o Claude do pacote dá e você corrige aqui. */
export function BancoDeAssets({ perfil, aoFechar }: { perfil: Perfil; aoFechar: () => void }) {
  const [busca, setBusca] = useState("");
  const [tipo, setTipo] = useState("");
  const [itens, setItens] = useState<Asset[] | null>(null);
  const [erro, setErro] = useState("");
  const carregar = useCallback(async () => {
    const { data, error } = await api.GET("/api/perfis/{perfil_id}/banco", {
      params: { path: { perfil_id: perfil.id }, query: { busca, ...(tipo ? { tipo } : {}) } } });
    if (error) setErro(mensagemDeErro(error)); else { setErro(""); setItens(data); }
  }, [perfil.id, busca, tipo]);
  useEffect(() => { const t = setTimeout(carregar, 250); return () => clearTimeout(t); }, [carregar]);

  const trocar = (novo: Asset) => setItens((antes) => antes?.map((a) => (a.id === novo.id ? novo : a)) ?? null);
  return (
    <Janela titulo="Banco de assets" aoFechar={aoFechar} larga>
      <div className="banco">
        <div className="linha">
          <label className="busca-banco"><Search size={14} />
            <input className="entrada" value={busca} onChange={(e) => setBusca(e.target.value)}
                   placeholder="Etiqueta, tema, nome, licença ou canal" aria-label="Buscar no banco" />
          </label>
          <div className="abas-mini" role="tablist">
            {TIPOS.map((t) => (
              <button key={t.tipo} role="tab" aria-selected={tipo === t.tipo} onClick={() => setTipo(t.tipo)}>{t.nome}</button>
            ))}
          </div>
        </div>
        {erro && <p className="erro-texto">{erro}</p>}
        {itens && !itens.length && (
          <p className="dica">{busca || tipo ? "Nada achado com essa busca." : "O banco ainda está vazio: ele enche sozinho quando uma montagem termina."}</p>
        )}
        <div className="banco-grade">
          {itens?.map((a) => <ItemDoBanco key={a.id} perfil={perfil} asset={a} aoMudar={trocar} />)}
        </div>
      </div>
    </Janela>
  );
}

function ItemDoBanco({ perfil, asset: a, aoMudar }: { perfil: Perfil; asset: Asset; aoMudar: (a: Asset) => void }) {
  const [editando, setEditando] = useState(false);
  const [texto, setTexto] = useState("");
  const [erro, setErro] = useState("");
  const url = urlDeMidia(`/api/perfis/${perfil.id}/banco/${a.id}/arquivo`);
  const abrir = () => { setTexto(a.etiquetas.join(", ")); setErro(""); setEditando(true); };
  const salvar = async () => {
    const { data, error } = await api.PUT("/api/perfis/{perfil_id}/banco/{asset_id}/etiquetas", {
      params: { path: { perfil_id: perfil.id, asset_id: a.id } }, body: { etiquetas: texto.split(",") } });
    if (error) { setErro(mensagemDeErro(error)); return; }
    aoMudar(data);
    setEditando(false);
  };
  return (
    <figure className="banco-item">
      {a.tipo === "musica" ? <div className="banco-musica"><Music size={28} /><audio src={url} controls preload="none" /></div>
        : <img src={url} alt={a.nome} loading="lazy" />}
      <figcaption>
        <strong title={[a.nome, ...(a.apelidos ?? [])].join(" · ")}>{a.nome}</strong>
        <span className="dica">{a.tipo_imagem ? `${a.tipo_imagem} · ` : ""}{a.licenca}{a.autor ? ` · ${a.autor}` : ""}</span>
        {editando ? (
          <span className="banco-editar">
            <input className="entrada" value={texto} onChange={(e) => setTexto(e.target.value)} autoFocus
                   onKeyDown={(e) => { if (e.key === "Enter") void salvar(); if (e.key === "Escape") { e.stopPropagation(); setEditando(false); } }}
                   placeholder="separe por vírgula" aria-label={`Etiquetas de ${a.nome}`} />
            <button className="botao icone" title="Salvar as etiquetas" onClick={() => void salvar()}><Check size={14} /></button>
            <button className="botao icone" title="Cancelar" onClick={() => setEditando(false)}><X size={14} /></button>
          </span>
        ) : (
          <span className="banco-etiquetas">
            {a.etiquetas.slice(0, 8).map((e) => <span key={e} className="etiqueta">{e}</span>)}
            <button className="botao icone mini" title="Corrigir as etiquetas" onClick={abrir}><Pencil size={12} /></button>
          </span>
        )}
        {erro && <span className="erro-texto">{erro}</span>}
        <span className="dica">Usado em {a.videos.map((v) => `${v.canal ? `${v.canal} ` : ""}${doisDigitos(v.numero)}`).join(", ")}</span>
      </figcaption>
    </figure>
  );
}
