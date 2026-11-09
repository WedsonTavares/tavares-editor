"""Trocar a frase de uma parte da narração, na aba Narração (pedido do Wedson em 09/11, no Short 03: a voz leu "ixam" no
lugar de "içam"). A troca vale para a fala, a legenda e o trecho do roteiro, e avisa o desenho que perderia a sincronia."""
from servidor.troca_de_fala import avisos_de_sincronia, texto_novo, trocar_no_roteiro

FALA = "Cavar pelas duas pontas não basta. Eles abrem dezenas de poços pela encosta e içam a pedra em baldes."
NOVA = "Cavar pelas duas pontas não basta. Eles abrem dezenas de poços pela encosta e sobem a pedra em baldes."


def test_sem_numero_a_legenda_vira_a_fala_nova():
    assert texto_novo(FALA, FALA, NOVA) == NOVA


def test_a_legenda_guarda_os_algarismos_e_troca_so_a_palavra():
    assert texto_novo("Trinta mil homens: 30.000 em 11 anos.", "Trinta mil homens: trinta mil em onze anos.",
                      "Trinta mil homens: trinta mil em onze anos de obra.") == "Trinta mil homens: 30.000 em 11 anos de obra."
    assert texto_novo("Ano 41, nas montanhas.", "Ano quarenta e um, nas montanhas.",
                      "Ano quarenta e um, nas serras.") == "Ano 41, nas serras."


def test_troca_no_numero_reescreve_a_legenda_pela_fala():
    """Quando a troca mexe no próprio número, não dá para saber o algarismo: a legenda fica igual à fala nova."""
    assert texto_novo("Ano 41 depois de Cristo.", "Ano quarenta e um depois de Cristo.",
                      "Ano quarenta e dois depois de Cristo.") == "Ano quarenta e dois depois de Cristo."


def test_o_roteiro_troca_o_trecho_da_cena():
    roteiro = f"# Short 03\n\n| Cena | Narração |\n| --- | --- |\n| S11 | {FALA} |\n| S12 | Ano cinquenta e dois. |\n"

    assert trocar_no_roteiro(roteiro, FALA, NOVA) == roteiro.replace(FALA, NOVA)


def test_o_roteiro_em_paragrafo_com_a_frase_um_pouco_diferente_troca_so_a_palavra():
    """O quadro-chave às vezes divide a frase do roteiro em duas cenas: a frase inteira não está lá, mas o trecho da
    palavra trocada está, uma vez só."""
    roteiro = "Cavar pelas duas pontas não basta.\n\nEles abrem dezenas de poços pela encosta e içam a pedra em baldes. Poço após poço.\n"
    fala = "Eles abrem dezenas de poços na encosta e içam a pedra em baldes."  # a cena escreveu "na", o roteiro "pela"
    nova = "Eles abrem dezenas de poços na encosta e sobem a pedra em baldes."

    assert trocar_no_roteiro(roteiro, fala, nova) == roteiro.replace("içam", "sobem")


def test_trecho_que_nao_esta_no_roteiro_nao_mexe_em_nada():
    assert trocar_no_roteiro("Outro texto qualquer.\n", FALA, NOVA) is None


def test_trecho_ambiguo_no_roteiro_nao_chuta():
    roteiro = "e içam a pedra. Depois, e içam a pedra outra vez.\n"
    assert trocar_no_roteiro(roteiro, "Eles e içam a pedra em baldes.", "Eles e sobem a pedra em baldes.") is None


def test_avisa_o_desenho_que_entrava_na_palavra_trocada():
    projeto = {"cenas": [
        {"id": "S11", "texto": "Antes.", "elementos": [{"tipo": "seta", "em": "S12:icam"}]},
        {"id": "S12", "texto": NOVA, "elementos": [
            {"tipo": "icone", "icone": "full-wood-bucket", "em": ":icam+0.2"},
            {"tipo": "faixa", "texto": "POÇOS", "em": ":pocos", "ate": ":baldes"},
            {"tipo": "lupa", "elementos": [{"tipo": "linha", "em": ":icam"}]}]}]}

    avisos = avisos_de_sincronia(projeto, "S12")

    assert len(avisos) == 3 and all("icam" in a for a in avisos)
    assert any("S11" in a for a in avisos)
