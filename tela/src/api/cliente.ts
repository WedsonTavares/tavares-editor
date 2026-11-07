import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

export type Perfil = components["schemas"]["Perfil"];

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

export const api = createClient<paths>({ baseUrl: "", headers: { "X-Tavares-Token": lerToken() } });

/** Texto em português a partir do erro que a API devolveu. */
export function mensagemDeErro(erro: unknown): string {
  const detalhe = (erro as { detail?: unknown } | undefined)?.detail;
  if (typeof detalhe === "string") return detalhe;
  if (Array.isArray(detalhe) && detalhe.length) {
    return detalhe.map((d: { msg?: string }) => (d.msg ?? "").replace(/^Value error, /, "")).join(" ");
  }
  return "Algo deu errado. Tente de novo.";
}
