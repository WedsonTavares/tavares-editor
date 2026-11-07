import { Power } from "lucide-react";

export function PainelDesligado() {
  return (
    <main className="entrada-painel">
      <div className="vazio">
        <Power size={40} />
        <strong>Painel desligado</strong>
        <span>Pode fechar esta janela. Para abrir de novo, use o atalho Tavares Editor da Área de Trabalho.</span>
      </div>
    </main>
  );
}
