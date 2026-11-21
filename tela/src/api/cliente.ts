import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

type Esquemas = components["schemas"];
export type Perfil = Esquemas["Perfil"];
export type Nicho = Esquemas["Nicho"];
export type Canal = Esquemas["Canal"];
export type Estilo = Esquemas["Estilo"];
export type Voz = Esquemas["Voz"];
export type Video = Esquemas["Video"];
export type Etapa = Esquemas["Etapa"];
export type ItemDaFila = Esquemas["ItemDaFila"];
export type SituacaoDaFila = Esquemas["SituacaoDaFila"];
export type Evento = Esquemas["Evento"];
export type Pergunta = Esquemas["Pergunta"];
export type PerguntaPendente = Esquemas["PerguntaPendente"];
export type ContaClaude = Esquemas["ContaClaude"];
export type ParteDaNarracao = Esquemas["ParteDaNarracao"];
export type RevisaoDosQuadros = Esquemas["RevisaoDosQuadros"];  // tarefa 122g
export type SituacaoDoPrograma = Esquemas["SituacaoDoPrograma"];
export type PacoteDePublicacao = Esquemas["PacoteDePublicacao"];
export type SituacaoDaMigracao = Esquemas["SituacaoDaMigracao"];
export type ResultadoDaMigracao = Esquemas["ResultadoDaMigracao"];
export type NovidadesDoPainel = Esquemas["NovidadesDoPainel"];
export type AtualizacaoAplicada = Esquemas["AtualizacaoAplicada"];
export type SituacaoDoYouTube = Esquemas["SituacaoDoYouTube"];
export type MetricasDoVideo = Esquemas["MetricasDoVideo"];
export type Placar = Esquemas["Placar"];
export type Pesquisa = Esquemas["Pesquisa"];
export type Candidato = Esquemas["Candidato"];
export type NichoDaPesquisa = Esquemas["NichoDaPesquisa"];
export type SugestaoDeCanal = Esquemas["SugestaoDeCanal"];
export type Estimativa = Esquemas["Estimativa"];
export type ListaDeProgramas = Esquemas["ListaDeProgramas"];
export type AndamentoDaInstalacao = Esquemas["AndamentoDaInstalacao"];
export type Conversa = Esquemas["Conversa"];
export type Pauta = Esquemas["Pauta"];
export type EstadoDaBusca = Esquemas["EstadoDaBusca"];  // tarefa 84: a busca do dia do canal
export type MaterialDoVideo = Esquemas["MaterialDoVideo"];
export type Decupagem = Esquemas["Decupagem"];
export type Ficha = Esquemas["Ficha"];
export type SkillPronta = Esquemas["SkillPronta"];
export type ListaDaFicha = Esquemas["ListaDaFicha"];

const CHAVE_TOKEN = "tavares-token";

/** O lançador abre a janela com ?t=<token>. Guardamos na sessão (sobrevive ao F5) e tiramos da barra. */
function lerToken(): string {
  const url = new URL(window.location.href);
  const t = url.searchParams.get("t");
  if (t) {
    sessionStorage.setItem(CHAVE_TOKEN, t);
    url.searchParams.delete("t");
    window.history.replaceState(null, "", url.pathname + url.search + url.hash);
  }
  return sessionStorage.getItem(CHAVE_TOKEN) ?? "";
}

export const token = lerToken();
export const api = createClient<paths>({ baseUrl: "", headers: { "X-Tavares-Token": token } });

/** Endereço para <audio>/<video>, que não mandam cabeçalho: o token vai na URL. */
export function urlDeMidia(caminho: string): string {
  return `${caminho}${caminho.includes("?") ? "&" : "?"}t=${encodeURIComponent(token)}`;
}

/** A API já devolve as mensagens em português, num texto só. */
export function mensagemDeErro(erro: unknown): string {
  const detalhe = (erro as { detail?: unknown } | undefined)?.detail;
  return typeof detalhe === "string" ? detalhe : "Algo deu errado. Tente de novo.";
}

/** Abre a pasta no Explorer. Devolve o erro em português, ou null. */
export async function abrirPasta(pasta: string): Promise<string | null> {
  const { error } = await api.POST("/api/sistema/abrir-pasta", { body: { pasta } });
  return error ? mensagemDeErro(error) : null;
}

/** 1 -> "01": o número como aparece no nome da pasta. */
export const doisDigitos = (n: number) => String(n).padStart(2, "0");
/** 1234 vira "1.234"; sem número, um traço. */
export const formatarNumero = (n: number | null | undefined) => (n == null ? "–" : n.toLocaleString("pt-BR"));
