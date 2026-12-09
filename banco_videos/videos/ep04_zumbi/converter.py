#!/usr/bin/env python3
"""roteiro.txt (formato de roteirista) -> roteiro.json (o que o motor e os geradores de áudio leem).

    python3 converter.py

Cada fala vira [quem, texto] em niveis[].falas, como no motor_longo, e a direção fica ao lado:
niveis[].planos / poses / notas (índice da fala -> código). Um `palavra^evento` vira um evento
"<nivel>.<evento>" ancorado nessa palavra.
"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent

CONFIG = {
    "titulo": "Apocalipse Zumbi: Preso no Mercado com a Moça do Caixa (Dia 1 ao Dia 30)",
    "formato": {"largura": 1920, "altura": 1080, "fps": 24},
    "vozes": {
        "N": {"nome": "Narrador Aranhudo BR 2", "voice_id": "LTIXAb1ZQ86NtBNBezuN"},
        "A": {"nome": "Aranhudo (voz A)", "voice_id": "YbsGzT7Y9yH8kUPHtGfw"},
        "K": {"nome": "Kelly caixa (voz C desenhada)", "voice_id": "Hv2wMH5LYVIj5sHYc3Om"},
    },
    "modelo_tts": "eleven_v4",
    # vozes usadas de fato neste episódio (Murf GEN3, ver motor_longo/gerar_vozes_murf.py)
    "vozes_murf": {
        "N": {"nome": "Heitor (conversa)", "voice_id": "pt-BR-heitor", "estilo": "Conversational"},
        "A": {"nome": "Benício", "voice_id": "pt-BR-benício"},
        "K": {"nome": "Eloa", "voice_id": "pt-BR-eloa"},
    },
    "cores_legenda": {"K": "#FF8AD8"},
    # o "zoom" do motor_longo vira o cartão de DIA entre as cenas
    "ritmo": {"zoom_s": 2.6, "fala_no_zoom": 2.3, "fim_nivel": 0.7, "gap": 0.18, "gap_troca": 0.1,
              "inicio": 0.4, "hold_min": 2.0, "cartao": 6.0, "fim_ultimo": 1.0, "pausa_extra": {}},
    "musica": [["tensao", "abertura", "dia7"], ["romance", "dia10", "dia15"], ["treino", "dia21", "dia21"],
               ["sombrio", "dia25", "dia29"], ["epico", "dia30", "fim"]],
    "ambiente": {"abertura": "zumbis", "dia1": "rua", "dia2": "zumbis", "dia3": "mercado", "dia7": "mercado",
                 "dia10": "zumbis", "dia11": "mercado", "dia15": "mercado", "dia21": "mercado",
                 "dia25": "zumbis", "dia29": "zumbis", "dia30": "noite", "final": "noite"},
    "gerar_sfx": {
        "rua": ["Brazilian neighborhood street morning ambience, distant cars, birds, people chatting far away", 14],
        "mercado": ["Small empty supermarket at night ambience, fluorescent light hum, refrigerator compressor drone", 14],
        "zumbis": ["Muffled crowd of cartoon zombies groaning behind a glass door, comedic, continuous", 14],
        "noite": ["Rooftop at night ambience, wind, distant sirens, far away cartoon zombie groans", 14],
        "gemido": ["Single cartoon zombie groan, comedic, wet and slow", 1.6],
        "miau": ["Angry cat hiss and meow", 1.2],
        "arranhao": ["Cat scratch swipe, three quick cartoon scratches on fabric", 0.8],
        "alarme": ["Loud fire alarm bell ringing in a supermarket", 3.0],
        "rodinhas": ["Shopping carts rolling away on tiled floor, rattling wheels, then crash", 2.5],
        "radio": ["Old portable radio static crackle and tuning", 1.5],
        "extintor": ["Fire extinguisher powder blast, long whoosh", 2.0],
        "fita": ["Duct tape pulled off the roll fast, ripping sound", 1.2],
        "etiqueta": ["Price labeling gun clicking rapidly many times", 1.5],
        "nhac": ["Cartoon bite chomp, teeth clack loudly", 0.6],
        "dente": ["Cartoon teeth bending like rubber, springy boing wobble", 1.0],
        "fogo": ["Fire igniting with a big whoosh, crackling flames", 2.0],
        "helicoptero": ["Helicopter approaching, rotor blades getting louder", 4.0],
        "apagar": ["Power outage, electrical hum shutting down, lights clicking off one by one", 2.0],
        "tranca": ["Heavy metal door lock clank and padlock click", 1.0],
        "laranja": ["Orange fruit hitting a face, comedic soft thud", 0.5],
        "grade": ["Metal ventilation grate rattling and creaking", 1.5],
        "telefone": ["old landline desk phone ringing twice, loud bell", 2.6],
        "plim": ["magical romantic sparkle chime", 1.4],
        "whoosh": ["Fast camera whip pan swoosh, short airy whoosh", 0.5],
    },
    "gerar_musicas": {
        "tensao": ["Comedic zombie suspense underscore, plucked pizzicato strings, low brass stabs, spooky but goofy, "
                   "steady tempo, instrumental, no vocals", 180000],
        "romance": ["Cheesy romantic Brazilian brega love ballad, smooth saxophone lead, electric keyboard, soft drums, "
                    "slow tempo, comedic and over the top, instrumental, no vocals", 180000],
        "treino": ["80s training montage rock, synth and electric guitar, motivational, comedic, fast tempo, "
                   "instrumental, no vocals", 120000],
        "sombrio": ["Sad dark ambient piano, slow, emotional, quiet, cinematic, instrumental, no vocals", 150000],
        "epico": ["Epic heroic orchestral rise with choir and drums, comedic undertone, triumphant ending, "
                  "instrumental, no vocals", 180000],
    },
    # [efeito, evento, ganho]: o evento é "<nivel>.<nome>"
    "efeitos": [
        ["gemido", "abertura.valdi", 0.6], ["miau", "dia1.gato", 0.5], ["arranhao", "dia1.arranhao", 0.7],
        ["radio", "dia1.radio", 0.5], ["gemido", "dia1.cliente", 0.6], ["tranca", "dia1.tranca", 0.7],
        ["rodinhas", "dia2.rodinha", 0.6], ["plim", "dia2.isqueiro", 0.5], ["alarme", "dia2.alarme", 0.35],
        ["radio", "dia3.radio", 0.5], ["tranca", "dia3.deposito", 0.4], ["gemido", "dia7.viram", 0.6],
        ["plim", "dia7.quase", 0.4], ["gemido", "dia10.valdi", 0.6], ["plim", "dia10.azeitona", 0.4],
        ["plim", "dia11.sorriu", 0.4], ["extintor", "dia11.extintor", 0.7], ["arranhao", "dia15.gato", 0.7],
        ["plim", "dia15.riu", 0.5], ["grade", "dia15.grade", 0.6], ["fita", "dia15.fita", 0.7],
        ["etiqueta", "dia15.etiqueta", 0.6], ["apagar", "dia21.luz", 0.6], ["laranja", "dia21.laranja", 0.6],
        ["apagar", "dia25.apagou", 0.7], ["tranca", "dia25.destrava", 0.6], ["rodinhas", "dia25.tropeca", 0.5],
        ["nhac", "dia29.mordida", 0.8], ["dente", "dia29.entortou", 0.8], ["gemido", "dia30.caminha", 0.5],
        ["fogo", "dia30.fogo", 0.8], ["helicoptero", "dia30.heli", 0.6], ["telefone", "dia30.telefone", 0.5],
        ["gemido", "dia30.telefone", 0.0],
    ],
    "cartao": ["HOMEM-ARANHUDO", "INSCREVA-SE (A VALDIRENE ESTÁ ESPERANDO)"],
}

LINHA = re.compile(r"^([NAK]):\s*(.*)$")


def main():
    niveis, eventos = [], []
    for bruta in (AQUI / "roteiro.txt").read_text(encoding="utf-8").splitlines():
        if bruta.startswith("== "):
            nid, nome, sup, cen = [x.strip() for x in bruta[3:].split("|")]
            niveis.append({"id": nid, "nome": nome, "sup": sup, "cenario": cen, "falas": [],
                           "planos": {}, "poses": {}, "notas": {}})
            continue
        m = LINHA.match(bruta)
        if not m:
            continue
        quem, resto = m.groups()
        nv = niveis[-1]
        nota = None
        if "#" in resto:
            resto, nota = resto.split("#", 1)
            nota = nota.strip()
        plano = re.search(r"@(\S+)", resto)
        pose = re.search(r"%(\S+)", resto)
        texto = re.sub(r"[@%]\S+", "", resto).strip()
        i = len(nv["falas"])
        for palavra, ev in re.findall(r"(\S+?)\^(\w+)", texto):
            eventos.append([nv["id"], i, re.sub(r"\[[^\]]*\]", "", palavra), f"{nv['id']}.{ev}"])
        texto = re.sub(r"\^\w+", "", texto)
        nv["falas"].append([quem, texto])
        if plano:
            nv["planos"][str(i)] = plano.group(1)
        if pose:
            nv["poses"][str(i)] = pose.group(1)
        if nota:
            nv["notas"][str(i)] = nota
    rot = dict(CONFIG)
    rot["niveis"] = niveis
    rot["eventos"] = eventos
    nomes = {e[3] for e in eventos}
    falta = [e for e in rot["efeitos"] if e[1] not in nomes]
    if falta:
        raise SystemExit(f"efeitos sem evento: {falta}")
    rot["efeitos"] = [e for e in rot["efeitos"] if e[2] > 0]
    (AQUI / "roteiro.json").write_text(json.dumps(rot, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(nv["falas"]) for nv in niveis)
    chars = sum(len(t) for nv in niveis for _, t in nv["falas"])
    print(f"{len(niveis)} cenas, {n} falas, {chars} caracteres, {len(eventos)} eventos")


if __name__ == "__main__":
    main()
