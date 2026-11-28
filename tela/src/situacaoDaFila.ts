import type { ItemDaFila, SituacaoDaFila } from "./api/cliente";

/** A situação que aparece no meio do topo da Fila (pedido do Wedson em 08/11): o que está acontecendo e como retomar. */
export type Situacao = { texto: string; tom: "normal" | "ok" | "aviso" | "erro" };

const hora = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "";

/** O bloco mais novo de cada etapa: os anteriores são o histórico de rodadas que já passaram. */
export function ultimosDasEtapas(fila: SituacaoDaFila | null): Map<number, number> {
  const ultimo = new Map<number, number>();
  fila?.itens.forEach((i) => ultimo.set(i.etapa_id, Math.max(i.id, ultimo.get(i.etapa_id) ?? 0)));
  return ultimo;
}

/** O estado que o selo do bloco mostra: no bloco mais novo, o da etapa (o bloco terminado pode ter deixado a etapa
 *  esperando conta, resposta ou aprovação); nos outros, o do próprio bloco. */
export function estadoDoBloco(i: ItemDaFila, ehOUltimo: boolean): string {
  if (i.estado === "rodando" || i.estado === "na_fila") return i.estado;
  if (i.estado === "falhou") return "falhou";
  return ehOUltimo ? i.etapa_estado : "concluida";
}

/** A situação de um bloco: o estado real, o motivo e o que fazer. */
export function situacaoDoBloco(i: ItemDaFila, ehOUltimo: boolean, pausada: boolean, andamento?: string,
                                soOutroVideo = false): Situacao {
  const quem = `${i.etapa} de "${i.video}"`;
  if (i.estado === "rodando") return { texto: `Rodando ${quem}${andamento ? `: ${andamento}` : "."}`, tom: "ok" };
  if (i.estado === "na_fila") {
    if (!pausada && soOutroVideo) {  // tarefa 124: a fila está rodando só outro vídeo
      return { texto: `${quem} está na fila, esperando: a fila está rodando só outro vídeo. Abra este vídeo e clique em `
        + "Retomar este vídeo.", tom: "aviso" };
    }
    return pausada
      ? { texto: `${quem} está na fila, mas a fila está pausada. Clique em Retomar para começar.`, tom: "aviso" }
      : { texto: `${quem} está na fila: roda assim que o que está na frente terminar.`, tom: "normal" };
  }
  if (!ehOUltimo) return { texto: `Rodada anterior de ${quem}: a etapa rodou de novo depois (veja o bloco mais à direita).`, tom: "normal" };
  if (i.estado === "falhou" || i.etapa_estado === "falhou") {
    return { texto: `${quem} falhou${i.terminado_em ? ` às ${hora(i.terminado_em)}` : ""}: ${i.mensagem ?? "veja o log"}. `
      + "Tentar de novo põe a etapa na fila outra vez.", tom: "erro" };
  }
  switch (i.etapa_estado) {
    case "esperando_conta":
      return { texto: `${quem} parou no limite do Claude. ${i.mensagem ?? ""} Volta sozinha quando uma conta liberar, `
        + (pausada ? "mas só com a fila andando: clique em Retomar." : "com a fila andando."), tom: "aviso" };
    case "esperando_resposta":
      return { texto: `O Claude fez perguntas em ${quem}. Responda na Conversa do ${i.video_id == null ? "canal" : "vídeo"}, no Inspetor (ela abre sozinha quando ele está aberto).`, tom: "aviso" };
    case "esperando_aprovacao":
      return { texto: `${quem} está pronto para você conferir. Aprove ou peça correção no Inspetor do ${i.video_id == null ? "canal" : "vídeo"}.`, tom: "aviso" };
    case "desatualizada":
      return { texto: `${quem} foi feito, mas uma etapa anterior mudou depois. Rode de novo no Inspetor.`, tom: "aviso" };
    case "na_fila": case "rodando":
      return { texto: `${quem} voltou para a fila.`, tom: "normal" };
    case "pronta":
      return { texto: `${quem} terminou e a etapa está pronta para rodar de novo (talvez com um pedido de correção).`, tom: "normal" };
    default:
      return { texto: `${quem} concluída${i.terminado_em ? ` às ${hora(i.terminado_em)}` : ""}.`, tom: "ok" };
  }
}

/** Sem bloco escolhido: o resumo da Fila inteira, do mais urgente para o menos. */
export function situacaoDaFila(fila: SituacaoDaFila | null, andamento: Record<number, string>): Situacao {
  if (!fila) return { texto: "", tom: "normal" };
  const ultimo = ultimosDasEtapas(fila);
  const rodando = fila.itens.find((i) => i.estado === "rodando");
  const naFila = fila.itens.filter((i) => i.estado === "na_fila").length;
  const atuais = fila.itens.filter((i) => ultimo.get(i.etapa_id) === i.id);
  const esperandoConta = atuais.find((i) => i.etapa_estado === "esperando_conta");
  const falhou = atuais.filter((i) => i.estado === "falhou" || i.etapa_estado === "falhou").length;
  if (rodando) {
    const extra = naFila ? ` · ${naFila} esperando na fila` : "";
    return { texto: `Rodando ${rodando.etapa} de "${rodando.video}"${andamento[rodando.id] ? `: ${andamento[rodando.id]}` : ""}${extra}`, tom: "ok" };
  }
  if (naFila && fila.pausada) return { texto: `Pausada com ${naFila} na fila. Clique em Retomar para começar.`, tom: "aviso" };
  if (naFila && fila.so_video != null) {  // tarefa 124: os de outros vídeos esperam o Retomar de cada um
    return { texto: `A fila está rodando só um vídeo: ${naFila} na fila esperando o Retomar do vídeo deles.`, tom: "aviso" };
  }
  if (esperandoConta) return situacaoDoBloco(esperandoConta, true, fila.pausada);
  const comVoce = atuais.find((i) => i.estado !== "falhou" && ["esperando_resposta", "esperando_aprovacao"].includes(i.etapa_estado));
  if (comVoce && !naFila) return situacaoDoBloco(comVoce, true, fila.pausada);
  if (naFila) return { texto: `${naFila} na fila.`, tom: "normal" };
  if (falhou) return { texto: `${falhou === 1 ? "1 etapa falhou" : `${falhou} etapas falharam`}. Clique no bloco para ver o motivo.`, tom: "erro" };
  if (fila.itens.length) return { texto: "Nada rodando. Clique num bloco para ver a situação dele.", tom: "normal" };
  return { texto: "", tom: "normal" };
}
