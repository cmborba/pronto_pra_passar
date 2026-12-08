#!/usr/bin/env python3
"""Linha do tempo + mixagem de um episódio longo (modelo "Viagem ao centro").

    python3 montar_timeline.py <pasta_do_episodio> [--so-timeline]

RITMO DO MODELO (pedido do time: nada de espaço vazio):
  - o silêncio do começo e do fim de cada clipe de voz é aparado pelo próprio áudio;
  - 0,15 s entre falas do mesmo locutor e 0,08 s na troca (resposta na lata);
  - a 1ª fala de cada nível começa DURANTE o mergulho do zoom (1,4 s depois de ele começar);
  - 0,3 s depois da última fala do nível o próximo zoom já começa;
  - pausa extra só onde a piada visual precisa (roteiro.json -> ritmo.pausa_extra).

Saídas no episódio: timeline.json (níveis, zooms, falas com tempo de cada palavra, boca do Aranhudo e do
narrador por frame, eventos visuais) e trilha.wav (vozes + música com ducking + ambiente + efeitos).
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np

MOTOR = Path(__file__).resolve().parent
SR = 44100
FPS = 24
RITMO_PADRAO = {"zoom_s": 3.6, "fala_no_zoom": 1.4, "fim_nivel": 0.30, "gap": 0.15, "gap_troca": 0.08,
                "inicio": 0.3, "hold_min": 2.0, "cartao": 5.0, "fim_ultimo": 0.8, "pausa_extra": {}}
LIMIAR = 0.02


def ler_audio(caminho):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(caminho), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def achar_audio(ep, sub, nome):
    for p in (ep / "audio" / sub / f"{nome}.mp3", MOTOR / "audio_comum" / f"{nome}.mp3"):
        if p.exists():
            return p
    raise SystemExit(f"áudio não encontrado: {sub}/{nome}.mp3")


def palavras_da_fala(alin):
    ch, ini, fim = alin["characters"], alin["character_start_times_seconds"], alin["character_end_times_seconds"]
    out, atual, t0, t1, tag = [], "", None, None, False
    for c, a, b in zip(ch, ini, fim):
        if c == "[":
            tag = True
        if tag:
            if c == "]":
                tag = False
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


def envelope_boca(voz, n_frames):
    hop = SR // FPS
    rms = np.array([np.sqrt(np.mean(voz[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n_frames)])
    ref = np.percentile(rms[rms > 1e-3], 95) if np.any(rms > 1e-3) else 1.0
    alvo = np.clip(rms / ref, 0, 1) ** 0.7
    out, v = np.zeros(n_frames), 0.0
    for i, a in enumerate(alvo):                 # abre rápido, fecha devagar: curva, sem tranco
        v += (a - v) * (0.65 if a > v else 0.35)
        out[i] = v
    return [round(float(x), 3) for x in out]


def em_loop(src, L, xf=4.0):
    x = int(xf * SR)
    out = src.copy()
    rampa = 0.5 - 0.5 * np.cos(np.pi * np.arange(x) / x)
    while len(out) < L:
        out[-x:] = out[-x:] * (1 - rampa) + src[:x] * rampa
        out = np.concatenate([out, src[x:]])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--so-timeline", action="store_true")
    ap.add_argument("--ate", default="", help="monta só até este nível (rascunho parcial)")
    args = ap.parse_args()
    ep = Path(args.episodio).resolve()
    rot = json.loads((ep / "roteiro.json").read_text(encoding="utf-8"))
    if args.ate:
        ids = [x["id"] for x in rot["niveis"]]
        rot["niveis"] = rot["niveis"][:ids.index(args.ate) + 1]
        ficam = {x["id"] for x in rot["niveis"]}
        rot["eventos"] = [e for e in rot.get("eventos", []) if e[0] in ficam]
        evs = {e[3] for e in rot["eventos"]}
        rot["efeitos"] = [e for e in rot.get("efeitos", []) if not isinstance(e[1], str) or e[1] in evs]
        rot["musica"] = [[f, de, ate if ate in ficam else "fim"] for f, de, ate in rot.get("musica", []) if de in ficam]
    R = dict(RITMO_PADRAO)
    R.update(rot.get("ritmo", {}))
    vozes = ep / "audio" / "vozes"

    t, quem_ant = 0.0, None
    niveis, falas, clips = [], [], {}
    for i, nv in enumerate(rot["niveis"]):
        ini = t
        cursor = R["inicio"] if i == 0 else ini - R["zoom_s"] + R["fala_no_zoom"]
        for j, (quem, texto) in enumerate(nv["falas"]):
            nome = f"{nv['id']}_{j}_{quem}"
            al = json.loads((vozes / f"{nome}.json").read_text(encoding="utf-8"))["alinhamento"]
            a = ler_audio(vozes / f"{nome}.mp3")
            clips[nome] = a
            som = np.where(np.abs(a) > LIMIAR)[0]
            lead = max(0.0, som[0] / SR - 0.02)
            tail = min(len(a) / SR, som[-1] / SR + 0.06)
            if quem_ant is not None and j > 0:
                cursor += R["gap_troca"] if quem != quem_ant else R["gap"]
            base = cursor - lead
            falas.append({"id": nome, "nivel": nv["id"], "i": j, "quem": quem, "t0": round(cursor, 3),
                          "arquivo_t0": round(base, 3), "dur": round(tail - lead, 3),
                          "humor": (re.match(r"\s*\[(\w+)\]", texto) or [None, "neutro"])[1],
                          "texto": re.sub(r"\[[^\]]*\]\s*", "", texto).strip(),
                          "palavras": [{"w": p["w"], "t0": round(base + p["t0"], 3), "t1": round(base + p["t1"], 3)}
                                       for p in palavras_da_fala(al)]})
            cursor += (tail - lead) + R["pausa_extra"].get(nome, 0.0)
            quem_ant = quem
        ultimo = i == len(rot["niveis"]) - 1
        if ultimo:
            fim = cursor + R["fim_ultimo"]
            niveis.append({"id": nv["id"], "nome": nv["nome"], "sup": nv.get("sup"), "n": i, "t0": round(ini, 3),
                           "t1": round(fim, 3), "zoom": None})
            t = fim
        else:
            fim = max(cursor + R["fim_nivel"], ini + R["hold_min"])
            niveis.append({"id": nv["id"], "nome": nv["nome"], "sup": nv.get("sup"), "n": i, "t0": round(ini, 3),
                           "t1": round(fim, 3), "zoom": [round(fim, 3), round(fim + R["zoom_s"], 3)]})
            t = fim + R["zoom_s"]
    cartao = [round(t, 3), round(t + R["cartao"], 3)]
    total = t + R["cartao"]

    eventos = {}
    for nv_id, j, palavra, ev in rot.get("eventos", []):
        f = next(x for x in falas if x["nivel"] == nv_id and x["i"] == j)
        p = next((p for p in f["palavras"] if normaliza(palavra) in normaliza(p["w"])), None)
        if p is None:
            raise SystemExit(f"palavra '{palavra}' não achada em {f['id']}: {f['texto']}")
        eventos[ev] = p["t0"]

    n_frames = int(round(total * FPS))
    n = int(total * SR) + SR
    voz = {q: np.zeros(n, np.float32) for q in sorted(set(rot["vozes"]) | {"A", "N"})}
    for f in falas:
        a = clips[f["id"]]
        k = int(f["arquivo_t0"] * SR)
        voz[f["quem"]][k:k + len(a)] += a[:n - k]

    tl = {"fps": FPS, "largura": 1920, "altura": 1080, "total_s": round(total, 3), "n_frames": n_frames,
          "niveis": niveis, "falas": falas, "eventos": eventos, "cartao_fim": cartao,
          **{f"boca_{q}": envelope_boca(v, n_frames) for q, v in voz.items()}}
    (ep / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    fal = sorted(falas, key=lambda f: f["t0"])
    vaos = [q["t0"] - (p["t0"] + p["dur"]) for p, q in zip(fal, fal[1:])]
    print(f"timeline: {total:.1f} s ({int(total // 60)}:{total % 60:04.1f}), {len(falas)} falas, "
          f"vão médio entre falas {np.mean(vaos):.2f} s (máx {max(vaos):.2f} s)")
    for x in niveis:
        z = f"zoom {x['zoom'][0]:.2f}-{x['zoom'][1]:.2f}" if x["zoom"] else "(fim)"
        print(f"  {x['id']:<10} {x['t0']:7.2f} -> {x['t1']:7.2f}   {z}")
    if args.so_timeline:
        return

    nv = {x["id"]: x for x in niveis}
    mus = np.zeros(n, np.float32)

    def inicio_nivel(i):
        x = nv[i]
        return 0.0 if x["n"] == 0 else x["t0"] - R["zoom_s"]

    def fim_nivel(i):
        if i == "fim":
            return total
        x = nv[i]
        return x["zoom"][1] if x["zoom"] else total

    for k, (faixa, de, ate) in enumerate(rot.get("musica", [])):
        src = ler_audio(achar_audio(ep, "musica", faixa))
        t0 = max(0.0, inicio_nivel(de) - (1.0 if k else 0))
        t1 = min(total, fim_nivel(ate) + (1.0 if ate != "fim" else 0))
        k0, k1 = int(t0 * SR), int(t1 * SR)
        L = k1 - k0
        seg = em_loop(src, L)[:L].copy()
        fd = int(2.0 * SR)
        env = np.ones(L, np.float32)
        if k:
            env[:fd] = 0.5 - 0.5 * np.cos(np.pi * np.arange(fd) / fd)
        if ate != "fim":
            env[-fd:] = np.minimum(env[-fd:], 0.5 + 0.5 * np.cos(np.pi * np.arange(fd) / fd))
        mus[k0:k1] += seg * env
    fim_fd = int(2.5 * SR)
    kt = int(total * SR)
    mus[kt - fim_fd:kt] *= np.linspace(1, 0, fim_fd)
    mus[kt:] = 0
    vv = sum(np.abs(v) for v in voz.values())
    bloco = SR // 50
    falando = np.array([vv[i:i + bloco].max() > 0.02 for i in range(0, n, bloco)], float)
    suav, s_ = np.zeros_like(falando), 0.0
    for i, x in enumerate(falando):
        s_ += (x - s_) * (0.25 if x > s_ else 0.03)
        suav[i] = s_
    mus *= 0.42 * np.repeat(1.0 - 0.6 * suav, bloco)[:n]

    amb = np.zeros(n, np.float32)
    for x in niveis:
        nome = rot.get("ambiente", {}).get(x["id"])
        if not nome:
            continue
        a = ler_audio(achar_audio(ep, "sfx", nome))
        t0 = max(0.0, x["t0"] - R["zoom_s"] * 0.6)
        t1 = x["zoom"][1] if x["zoom"] else total
        k0, k1 = int(t0 * SR), min(int(t1 * SR), n)
        L = k1 - k0
        seg = a[np.arange(L) % len(a)]
        fd = min(int(2.0 * SR), L // 2)
        env = np.ones(L, np.float32)
        env[:fd] = np.linspace(0, 1, fd)
        env[-fd:] = np.linspace(1, 0, fd)
        amb[k0:k1] += seg * env * 0.20

    sfx = np.zeros(n, np.float32)

    def toca(nome, t, g):
        a = ler_audio(achar_audio(ep, "sfx", nome))
        k0 = int(max(t, 0) * SR)
        L = min(len(a), n - k0)
        if L > 0:
            sfx[k0:k0 + L] += a[:L] * g

    for x in niveis:
        if x["zoom"]:
            toca("zoom", x["zoom"][0] - 0.2, 0.45)
    for nome, ev, g in rot.get("efeitos", []):
        toca(nome, eventos[ev] if isinstance(ev, str) else float(ev), g)
    auto = ep / "efeitos_auto.json"          # efeitos calculados pelo motor (ex.: whoosh das viradas de câmera)
    if auto.exists():
        for nome, t_ef, g in json.loads(auto.read_text(encoding="utf-8")):
            if t_ef < total:
                toca(nome, t_ef, g)
    toca("ding", cartao[0] + 0.3, 0.4)

    mix = sum(voz.values()) + mus + amb + sfx
    pico = np.max(np.abs(mix))
    if pico > 0.98:
        mix *= 0.98 / pico
    bruto = ep / "trilha_bruta.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-t", f"{total:.3f}", str(bruto)], input=mix.astype(np.float32).tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "2", str(ep / "trilha.wav")], check=True)
    bruto.unlink()
    print("trilha.wav pronta")


if __name__ == "__main__":
    main()
