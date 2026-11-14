import type { Perfil } from "./api/cliente";

/** O perfil aberto nesta janela (a escolha de "Quem está usando", guardada na sessão). */
export const CHAVE_PERFIL = "tavares-perfil";

export function lerPerfilDaSessao(): Perfil | null {
  try {
    return JSON.parse(sessionStorage.getItem(CHAVE_PERFIL) ?? "null");
  } catch {
    return null;
  }
}

/** Tarefa 114: a fila de cada perfil. O pausar, o retomar e a situação da fila vão com o perfil aberto. */
export const doPerfilAberto = () => {
  const perfil = lerPerfilDaSessao();
  return perfil ? { query: { perfil_id: perfil.id } } : {};
};
