"""Os arquivos do Windows não rodam aqui; este teste garante pelo menos o formato que o cmd e o PowerShell 5.1 exigem."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def test_os_bat_tem_crlf_e_a_parte_do_cmd_so_tem_ascii():
    for nome in ("INSTALAR.bat", "ABRIR_PAINEL.bat"):
        dados = (RAIZ / nome).read_bytes()
        assert b"\n" not in dados.replace(b"\r\n", b""), f"{nome}: linha sem CRLF"
        parte_do_cmd = dados.split(b"#BAIXAR")[0]
        parte_do_cmd.decode("ascii")  # o cmd lê no código de página do console: acento quebraria


def test_o_instalar_sozinho_tem_o_powershell_depois_do_marcador():
    linhas = (RAIZ / "INSTALAR.bat").read_text(encoding="utf-8").splitlines()
    assert linhas.count("#BAIXAR") == 1
    assert {":baixar", ":fim"} <= set(linhas)
    powershell = "\n".join(linhas[linhas.index("#BAIXAR") + 1:])
    assert "git clone $repositorio $destino" in powershell
    assert "Perguntar-Sim" in powershell  # Git e download só com o seu S
    assert not any(l.startswith(":") for l in linhas[linhas.index("#BAIXAR"):])  # o goto do cmd não confunde com rótulo


def test_o_ps1_tem_bom_para_o_powershell_5_ler_os_acentos():
    assert (RAIZ / "instalador" / "instalar.ps1").read_bytes().startswith(b"\xef\xbb\xbf")


def test_o_git_guarda_os_bat_sem_converter_as_linhas():
    atributos = (RAIZ / ".gitattributes").read_text(encoding="utf-8")
    assert "*.bat   -text" in atributos


def test_o_servidor_nao_roda_a_partir_do_abrir_painel():
    """O cmd lê o .bat pela posição: se o Atualizar trocar o arquivo com o servidor rodando dele, o cmd se perde."""
    bat = (RAIZ / "ABRIR_PAINEL.bat").read_text(encoding="ascii")
    assert "%~f0" not in bat and "goto" not in bat
    assert 'cmd /c "".venv\\Scripts\\python.exe" -m servidor || pause"' in bat


def test_acompanhar_ao_vivo_no_windows_abre_o_powershell_seguindo_o_log(monkeypatch):
    """O "start" do cmd só trata o primeiro argumento como título se ele vier entre aspas (com espaço, o Python põe)."""
    import subprocess
    from pathlib import PureWindowsPath
    from servidor import sistema
    chamadas = []
    monkeypatch.setattr(sistema, "WINDOWS", True)
    monkeypatch.setattr(sistema.subprocess, "Popen", lambda args, **kw: chamadas.append(args))

    sistema.SistemaDoComputador().acompanhar(PureWindowsPath(r"C:\Videos Dark Tavares\02 - Lagos\logs\06-roteiro.log"), "Roteiro de 'Lagos'")

    args = chamadas[0]
    assert args[:4] == ["cmd", "/c", "start", "Acompanhar ao vivo"] and " " in args[3]
    assert '"Acompanhar ao vivo"' in subprocess.list2cmdline(args)
    assert r"Get-Content -LiteralPath 'C:\Videos Dark Tavares\02 - Lagos\logs\06-roteiro.log'" in args[-1] and "-Wait" in args[-1]
    assert "'Roteiro de ''Lagos'''" in args[-1]
