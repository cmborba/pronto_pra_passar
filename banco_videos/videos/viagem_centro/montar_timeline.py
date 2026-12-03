#!/usr/bin/env python3
"""Monta a linha do tempo do vídeo longo a partir das falas geradas e mixa a trilha.

Saídas:
  timeline.json  -> início/fim de cada nível e de cada zoom, cada fala com o tempo de cada palavra,
                    a abertura da boca do Aranhudo por frame (sincronia labial) e os eventos visuais
  trilha.wav     -> vozes + música (abaixa sozinha sob a voz) + ambiente de cada nível + efeitos

    python3 montar_timeline.py            # timeline + trilha
    python3 montar_timeline.py --so-timeline
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
SR = 44100
FPS = 24
# RITMO (regra do modelo): nada de espaço vazio. Fala colada na outra e narração durante o zoom.
ZOOM_S = 3.6           # duração de cada mergulho de zoom
FALA_NO_ZOOM = 1.4     # a 1ª fala do nível começa 1,4 s depois do início do mergulho (sem silêncio no zoom)
FIM_NIVEL = 0.30       # respiro depois da última fala antes do próximo zoom
GAP = 0.15             # mesmo locutor
GAP_TROCA = 0.08       # troca de locutor: resposta na lata (timing de comédia)
PAUSA_EXTRA = {        # só o tempo da piada visual acontecer
    "cidade_3_N": 0.7, "celula_1_N": 0.5, "dna_3_N": 0.3, "atomo_1_N": 0.5, "universo_1_N": 0.4,
    "quarto_fim_0_N": 0.3,
}
LIMIAR = 0.02          # o que é "som" ao aparar o silêncio de começo/fim de cada clipe
FINAL_CUTUCA = 3.6     # Aranhudo tira meleca no fim (frames 0..92 do ciclo da meleca + respiro)
FINAL_ZOOM = 3.6
CARTAO_FIM = 4.5
AMBIENTE = {"quarto": "quarto", "nariz": "caverna", "meleca": "meleca", "cidade": "cidade", "celula": "celula",
            "dna": "dna", "atomo": "atomo", "quarks": "atomo", "universo": "cosmos", "planeta": "noite",
            "quarto_fim": "quarto"}
# palavras que disparam eventos visuais: (nível, fala, palavra) -> nome do evento
EVENTOS = [
    ("meleca", 1, "salgadinho", "salgadinho"), ("meleca", 1, "cabelo", "cabelo"),
    ("meleca", 1, "tampinha", "tampinha"), ("meleca", 2, "tampinha", "tampinha_grito"),
    ("meleca", 3, "brilho", "brilho"),
    ("cidade", 1, "mesma", "mesma_cara"), ("cidade", 3, "exatamente", "cutucam"),
    ("celula", 0, "núcleo", "nucleo"), ("celula", 0, "mitocôndrias", "mitocondrias"),
    ("celula", 1, "Aranhudo", "dormem"), ("celula", 3, "greve", "greve"),
    ("dna", 1, "barriga", "gene1"), ("dna", 1, "preguiça", "gene2"), ("dna", 1, "heroísmo", "gene3"),
    ("dna", 3, "carregando", "carregando"),
    ("atomo", 1, "chinelo", "chinelo"),
    ("quarks", 1, "up", "up"), ("quarks", 1, "down", "down"), ("quarks", 1, "preguiça", "preguica"),
    ("quarks", 3, "Prepare-se", "vazio"),
    ("universo", 1, "centro", "aranha_galaxia"),
    ("planeta", 0, "casa", "casa"),
    ("quarto_fim", 3, "explodir", "explodir"),
]


def ler_audio(caminho):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(caminho), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def palavras_da_fala(alin):
    """Junta caracteres em palavras com tempo, pulando as tags de emoção [assim]."""
    ch, ini, fim = alin["characters"], alin["character_start_times_seconds"], alin["character_end_times_seconds"]
    out, atual, t0, t1, dentro_tag = [], "", None, None, False
    for c, a, b in zip(ch, ini, fim):
        if c == "[":
            dentro_tag = True
        if dentro_tag:
            if c == "]":
                dentro_tag = False
            continue
        if c.isspace():
            if atual.strip():
                out.append({"w": atual, "t0": t0, "t1": t1})
            atual, t0 = "", None
            continue
        if t0 is None:
            t0 = a
        atual += c
        t1 = b
    if atual.strip():
        out.append({"w": atual, "t0": t0, "t1": t1})
    return out


def normaliza(w):
    return re.sub(r"[^\wáéíóúâêôãõçà-]", "", w.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--so-timeline", action="store_true")
    args = ap.parse_args()
    rot = json.loads((AQUI / "roteiro.json").read_text(encoding="utf-8"))
    vozes = AQUI / "audio" / "vozes"

    t = 0.0
    niveis, falas = [], []
    quem_ant = None
    for i, nv in enumerate(rot["niveis"]):
        ini = t
        cursor = 0.3 if i == 0 else ini - ZOOM_S + FALA_NO_ZOOM
        for j, (quem, texto) in enumerate(nv["falas"]):
            nome = f"{nv['id']}_{j}_{quem}"
            d = json.loads((vozes / f"{nome}.json").read_text(encoding="utf-8"))
            al = d["alinhamento"]
            a = ler_audio(vozes / f"{nome}.mp3")
            som = np.where(np.abs(a) > LIMIAR)[0]
            lead = max(0.0, som[0] / SR - 0.02)
            tail = min(len(a) / SR, som[-1] / SR + 0.06)
            if quem_ant is not None and j > 0:
                cursor += GAP_TROCA if quem != quem_ant else GAP
            base = cursor - lead              # onde o arquivo começa (o silêncio inicial fica antes)
            pal = palavras_da_fala(al)
            falas.append({"id": nome, "nivel": nv["id"], "i": j, "quem": quem, "t0": round(cursor, 3),
                          "arquivo_t0": round(base, 3),
                          "dur": round(tail - lead, 3), "texto": re.sub(r"\[[^\]]*\]\s*", "", texto).strip(),
                          "palavras": [{"w": p["w"], "t0": round(base + p["t0"], 3), "t1": round(base + p["t1"], 3)}
                                       for p in pal]})
            cursor += (tail - lead) + PAUSA_EXTRA.get(nome, 0.0)
            quem_ant = quem
        ultimo = i == len(rot["niveis"]) - 1
        if ultimo:
            fim_hold = cursor + 0.1 + FINAL_CUTUCA
            niveis.append({"id": nv["id"], "nome": nv["nome"], "n": i, "t0": round(ini, 3), "t1": round(fim_hold, 3),
                           "cutuca": round(cursor + 0.1, 3),
                           "zoom": [round(fim_hold, 3), round(fim_hold + FINAL_ZOOM, 3)]})
            t = fim_hold + FINAL_ZOOM
        else:
            fim_hold = max(cursor + FIM_NIVEL, ini + 2.0)
            niveis.append({"id": nv["id"], "nome": nv["nome"], "n": i, "t0": round(ini, 3), "t1": round(fim_hold, 3),
                           "zoom": [round(fim_hold, 3), round(fim_hold + ZOOM_S, 3)]})
            t = fim_hold + ZOOM_S
    cartao = [round(t, 3), round(t + CARTAO_FIM, 3)]
    total = t + CARTAO_FIM

    eventos = {}
    for nv, j, palavra, ev in EVENTOS:
        f = next(x for x in falas if x["nivel"] == nv and x["i"] == j)
        p = next((p for p in f["palavras"] if normaliza(palavra) in normaliza(p["w"])), None)
        if p is None:
            raise SystemExit(f"palavra '{palavra}' não achada em {f['id']}: {f['texto']}")
        eventos[ev] = p["t0"]

    n_frames = int(round(total * FPS))
    # ---- áudio
    voz_A = np.zeros(int(total * SR) + SR, np.float32)
    voz_N = np.zeros_like(voz_A)
    for f in falas:
        a = ler_audio(vozes / f"{f['id']}.mp3")
        k = int(f["arquivo_t0"] * SR)
        (voz_A if f["quem"] == "A" else voz_N)[k:k + len(a)] += a[:len(voz_A) - k]

    # boca do Aranhudo: energia por frame, suavizada (abre rápido, fecha devagar = curva, sem tranco)
    hop = SR // FPS
    rms = np.array([np.sqrt(np.mean(voz_A[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n_frames)])
    ref = np.percentile(rms[rms > 1e-3], 95) if np.any(rms > 1e-3) else 1.0
    alvo = np.clip(rms / ref, 0, 1) ** 0.7
    boca = np.zeros(n_frames)
    v = 0.0
    for i, a in enumerate(alvo):
        v += (a - v) * (0.65 if a > v else 0.35)
        boca[i] = v

    tl = {"fps": FPS, "largura": 1920, "altura": 1080, "total_s": round(total, 3), "n_frames": n_frames,
          "niveis": niveis, "falas": falas, "eventos": eventos, "cartao_fim": cartao,
          "boca_A": [round(float(x), 3) for x in boca]}
    (AQUI / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"timeline: {total:.1f} s ({int(total // 60)}:{total % 60:04.1f}), {n_frames} frames, {len(falas)} falas")
    for nv in niveis:
        print(f"  {nv['id']:<11} {nv['t0']:7.2f} -> {nv['t1']:7.2f}   zoom {nv['zoom'][0]:.2f}-{nv['zoom'][1]:.2f}")
    if args.so_timeline:
        return

    # ---- música: documentário até o zoom dos quarks, cósmica até o planeta, documentário no final
    n = len(voz_A)
    mus = np.zeros(n, np.float32)
    doc = ler_audio(AQUI / "audio/musica/doc.mp3")
    cos = ler_audio(AQUI / "audio/musica/cosmos.mp3")
    nv = {x["id"]: x for x in niveis}
    t_cos0, t_cos1 = nv["atomo"]["zoom"][0], nv["planeta"]["zoom"][1]

    def em_loop(src, L, xf=4.0):
        """Repete a música emendando com crossfade em cosseno (sem estalo na volta)."""
        x = int(xf * SR)
        out = src.copy()
        rampa = 0.5 - 0.5 * np.cos(np.pi * np.arange(x) / x)
        while len(out) < L:
            out[-x:] = out[-x:] * (1 - rampa) + src[:x] * rampa
            out = np.concatenate([out, src[x:]])
        return out

    def faixa(src, t0, t1, fade=2.0, offset=0.0):
        k0, k1 = int(t0 * SR), min(int(t1 * SR), n)
        L = k1 - k0
        o = int(offset * SR)
        seg = em_loop(src, L + o)[o:o + L].copy()
        fd = int(fade * SR)
        env = np.ones(L, np.float32)
        env[:fd] = 0.5 - 0.5 * np.cos(np.pi * np.arange(min(fd, L)) / fd)[:L]
        env[-fd:] = np.minimum(env[-fd:], 0.5 + 0.5 * np.cos(np.pi * np.arange(fd) / fd))
        mus[k0:k1] += seg * env

    faixa(doc, 0, t_cos0 + 1.0, fade=0.05)
    faixa(cos, t_cos0 - 1.0, t_cos1 + 1.0)
    faixa(doc, t_cos1 - 1.0, total, offset=20.0)
    fim_fd = int(2.5 * SR)
    k = int(total * SR)
    mus[k - fim_fd:k] *= np.linspace(1, 0, fim_fd)
    mus[k:] = 0

    # abaixa a música quando alguém fala (envelope suave)
    voz = np.abs(voz_A) + np.abs(voz_N)
    bloco = SR // 50
    env_v = np.array([voz[i:i + bloco].max() for i in range(0, n, bloco)])
    falando = (env_v > 0.02).astype(float)
    suav = np.zeros_like(falando)
    s = 0.0
    for i, x in enumerate(falando):
        s += (x - s) * (0.25 if x > s else 0.03)
        suav[i] = s
    duck = np.repeat(1.0 - 0.6 * suav, bloco)[:n]
    mus *= 0.42 * duck

    # ambiente de cada nível (em loop, entra e sai em fade junto com o zoom)
    amb = np.zeros(n, np.float32)
    for x in niveis:
        a = ler_audio(AQUI / "audio/sfx" / f"{AMBIENTE[x['id']]}.mp3")
        t0 = max(0.0, x["t0"] - ZOOM_S * 0.6)
        t1 = x["zoom"][1]
        k0, k1 = int(t0 * SR), min(int(t1 * SR), n)
        L = k1 - k0
        seg = a[np.arange(L) % len(a)]
        fd = min(int(2.0 * SR), L // 2)
        env = np.ones(L, np.float32)
        env[:fd] = np.linspace(0, 1, fd)
        env[-fd:] = np.linspace(1, 0, fd)
        amb[k0:k1] += seg * env * 0.20

    sfx = np.zeros(n, np.float32)

    def toca(nome, t, g=1.0):
        a = ler_audio(AQUI / "audio/sfx" / f"{nome}.mp3")
        k0 = int(t * SR)
        L = min(len(a), n - k0)
        if L > 0:
            sfx[k0:k0 + L] += a[:L] * g

    for x in niveis:
        toca("zoom", x["zoom"][0] - 0.2, 0.45)
    toca("cutuca", nv["quarto_fim"]["cutuca"] + 1.7, 0.7)
    for ev, g in (("tampinha", 0.35), ("gene1", 0.35), ("gene2", 0.35), ("greve", 0.35), ("casa", 0.3)):
        toca("ding", eventos[ev], g)
    toca("carregando", eventos["carregando"] - 0.3, 0.35)
    toca("boing", eventos["chinelo"], 0.4)
    toca("boing", eventos["preguica"], 0.35)
    toca("ding", cartao[0] + 0.3, 0.4)

    mix = voz_A * 1.0 + voz_N * 1.0 + mus + amb + sfx
    pico = np.max(np.abs(mix))
    if pico > 0.98:
        mix *= 0.98 / pico
    bruto = AQUI / "trilha_bruta.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-t", f"{total:.3f}", str(bruto)], input=mix.astype(np.float32).tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "2", str(AQUI / "trilha.wav")], check=True)
    bruto.unlink()
    print("trilha.wav pronta")


if __name__ == "__main__":
    main()
