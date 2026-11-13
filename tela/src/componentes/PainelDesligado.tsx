import { Power, RefreshCw } from "lucide-react";

export function PainelDesligado({ reabrindo = false }: { reabrindo?: boolean }) {
  return (
    <main className="entrada-painel">
      <div className="vazio">
        {reabrindo ? <RefreshCw size={40} /> : <Power size={40} />}
        <strong>{reabrindo ? "Reabrindo o painel" : "Painel desligado"}</strong>
        <span>{reabrindo
          ? "A versão nova abre numa janela nova em instantes. Se esta janela não fechar sozinha, pode fechar."
          : "Pode fechar esta janela. Para abrir de novo, use o atalho Tavares Editor da Área de Trabalho."}</span>
      </div>
    </main>
  );
}
