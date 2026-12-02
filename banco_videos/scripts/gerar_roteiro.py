#!/usr/bin/env python3
"""Gera roteiro, prompts e shotlist de um tema a partir do banco.

Uso:
    python3 banco_videos/scripts/gerar_roteiro.py --listar
    python3 banco_videos/scripts/gerar_roteiro.py fosforos
    python3 banco_videos/scripts/gerar_roteiro.py pipoca --sem-pos-creditos

Saída em banco_videos/saida/<tema>/:
    roteiro.md       decupagem completa preenchida com o tema
    prompts.tsv      um prompt de imagem por pose (id<TAB>arquivo<TAB>prompt), para gerar em lote
    prompts_video.md um prompt de image-to-video por plano, com tempos
    shotlist.json    entrada do render_animatic.py
"""
import argparse
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FPS = 24

CAMERA_EN = {
    "fixa": "locked-off static camera",
    "reenquadre_curto": "small quick camera reframe following the arm (ease-out)",
    "2x pan_ease (rápido + lento)": "camera trucks right twice with ease-in-out: a fast 7-frame move, then a slower 19-frame move following the chain reaction",
    "push_in_tensao + tremor_impacto": "very slow push-in (+3%) with a short impact shake near the end",
    "tremor_impacto": "short camera shake on landing",
    "squash leve": "static camera, slight bounce",
    "dutch + deriva": "tilted dutch angle, slow upward drift",
    "zoom_out_revelacao": "camera follows the jump, then a very fast 3-frame zoom out revealing the hero in the foreground",
    "mao_seguindo": "handheld camera gently following the head movement",
}


def carregar():
    banco = json.loads((BASE / "banco.json").read_text(encoding="utf-8"))
    temas = json.loads((BASE / "temas.json").read_text(encoding="utf-8"))["temas"]
    return banco, {t["id"]: t for t in temas}


def preencher(texto, slots):
    def troca(m):
        chave = m.group(1)
        return str(slots.get(chave, m.group(0)))
    return re.sub(r"\{([A-Z_]+)\}", troca, texto)


def tc(frame0):
    return f"{frame0 / FPS:05.2f}s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tema", nargs="?")
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--sem-pos-creditos", action="store_true", help="remove o plano S21 opcional")
    args = ap.parse_args()

    banco, temas = carregar()
    if args.listar or not args.tema:
        for t in temas.values():
            print(f"{t['id']:<24} {t['titulo']}")
        return
    if args.tema not in temas:
        raise SystemExit(f"Tema '{args.tema}' não existe. Use --listar.")
    tema = temas[args.tema]
    pers = banco["personagem"]
    slots = dict(tema)
    slots.update({
        "ANTAGONISTA": pers["nome"],
        "ANTAG": pers["prompt_curto_en"],
        "HAND_EN": pers["mao_en"],
    })
    estilo = banco["estilo"]["prompt_base_en"]
    neg = pers["negativo_en"]

    planos = [p for p in banco["planos"] if not (args.sem_pos_creditos and p["id"].startswith("S21"))]

    out = BASE / "saida" / tema["id"]
    out.mkdir(parents=True, exist_ok=True)

    md = [f"# Roteiro: {tema['titulo']}", "",
          f"**Tema:** `{tema['id']}` · **Antagonista:** {pers['nome']} · **Legenda sugerida:** {tema['legenda']}",
          f"**Hashtags:** {' '.join(tema['hashtags'])}", "",
          f"**Paleta do tema:** objeto `{tema['paleta']['objeto']}` · corpo `{tema['paleta']['corpo']}` · ameaça {', '.join('`'+c+'`' for c in tema['paleta']['ameaca'])} · fundo {', '.join('`'+c+'`' for c in tema['paleta']['fundo'])}", "",
          f"**Estilo (colar em todo prompt):** `{estilo}`", "",
          f"**Negativo:** `{neg}`", "", "---", ""]
    tsv = ["id\tarquivo\tprompt"]
    vid = [f"# Prompts image-to-video: {tema['titulo']}", "",
           "Use a imagem da 1ª pose de cada plano como frame inicial. Duração = coluna 'dur'.", ""]
    shotlist = {"tema": tema["id"], "fps": FPS, "largura": banco["specs"]["largura"],
                "altura": banco["specs"]["altura"], "planos": []}

    inicio = 0
    for p in planos:
        dur = p["dur_f"]
        acao = preencher(p["acao"], slots)
        md += [f"## {p['id']} · ato {p['ato']} · {tc(inicio)} → {tc(inicio + dur)} · {dur} frames ({dur / FPS:.2f}s)", "",
               f"- **Plano:** {p['plano']}",
               f"- **Câmera:** {p['camera']['tipo']} · canvas {p['camera']['canvas'][0]}×{p['camera']['canvas'][1]}",
               f"- **Ação:** {acao}",
               f"- **Expressões:** {p['expressao']}",
               f"- **Áudio:** {p['audio']}", "",
               "| pose | frame local | tempo | arquivo | prompt |", "|---|---|---|---|---|"]
        poses_out = []
        vlinhas = []
        vistos = set()
        for pose in p["poses"]:
            desc = preencher(pose["desc_en"], slots)
            arq = f"{p['id']}_{pose['id']}.png"
            prompt = f"{desc}. {estilo}"
            md.append(f"| {pose['id']} | {pose['f']} | {pose['f'] / FPS:.2f}s | `{arq}` | {desc} |")
            if pose["id"] not in vistos and not desc.startswith("("):
                tsv.append(f"{p['id']}_{pose['id']}\t{arq}\t{prompt}")
            vistos.add(pose["id"])
            poses_out.append({"f": pose["f"], "id": pose["id"], "arquivo": arq, "desc": desc})
            if not desc.startswith("("):
                vlinhas.append(f"{pose['f'] / FPS:.2f}s: {desc}")
        md.append("")
        cam_en = CAMERA_EN.get(p["camera"]["tipo"], p["camera"]["tipo"])
        vid += [f"## {p['id']} · dur {dur / FPS:.2f}s ({dur} f)", "", "```",
                f"{cam_en}. Hand-drawn 2D cartoon animation on twos, snappy timing with anticipation and holds.",
                *vlinhas, "```", ""]
        shotlist["planos"].append({"id": p["id"], "inicio_f": inicio, "dur_f": dur,
                                   "camera": p["camera"], "poses": poses_out})
        inicio += dur

    md += ["---", "", f"**Duração total:** {inicio} frames = {inicio / FPS:.2f}s",
           "", "### Pontos de sincronia com a música", ""]
    md += [f"- frame {s['frame']} ({s['frame'] / FPS:.2f}s): {s['evento']}" for s in banco["audio"]["pontos_de_sincronia_obrigatorios"]]

    (out / "roteiro.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "prompts.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    (out / "prompts_video.md").write_text("\n".join(vid) + "\n", encoding="utf-8")
    (out / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK: {out} ({len(planos)} planos, {inicio} frames, {len(tsv) - 1} imagens para gerar)")


if __name__ == "__main__":
    main()
