"""Localiza vídeos sem áudio e oferece enviá-los à Lixeira."""
import json
import os
import shutil
import subprocess as sp
from pathlib import Path
from tempfile import TemporaryFile
from tkinter import Tk, filedialog, messagebox

EXTENSOES = set(".mp4 .mov .mkv .avi .webm .m4v .wmv .flv .mpg .mpeg .3gp .ts .mts .m2ts .ogv .vob .asf .divx .3g2 .mxf".split())
SEM_FAIXA = "Sem faixa de áudio"
SILENCIO = "Silêncio digital"
SOM = "Com sinal de áudio"


def silenciosa(arquivo, indice):
    # Mantém os canais separados e evita arredondar sinais fracos para zero.
    comando = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(arquivo),
               "-map", f"0:{indice}", "-vn", "-sn", "-dn", "-f", "f64le", "pipe:1"]
    with TemporaryFile() as erros, sp.Popen(comando, stdout=sp.PIPE, stderr=erros) as proc:
        recebeu = False
        try:
            while bloco := proc.stdout.read(65536):
                recebeu = True
                if len(bloco) % 8:
                    raise ValueError("Amostra incompleta")
                if bloco.count(0) != len(bloco) and any(memoryview(bloco).cast("d")):
                    return False
            if proc.wait() or erros.tell() or not recebeu:
                erros.seek(0)
                raise ValueError(erros.read(300).decode(errors="replace") or "Áudio ilegível ou vazio")
            return True
        finally:
            if proc.poll() is None:
                proc.kill()


def analisar(arquivo, completo):
    resultado = sp.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=index,codec_type,width,height:stream_disposition=attached_pic",
                        "-of", "json", str(arquivo)], capture_output=True, timeout=60)
    if resultado.returncode or resultado.stderr:
        raise ValueError(resultado.stderr[:300].decode(errors="replace") or "Falha na leitura")
    faixas = json.loads(resultado.stdout)["streams"]
    if not any(f.get("codec_type") == "video" and f.get("width") and f.get("height")
               and not f["disposition"]["attached_pic"] for f in faixas):
        raise ValueError("Nenhuma faixa de vídeo válida")
    if any(f.get("codec_type", "unknown") == "unknown" for f in faixas):
        raise ValueError("Faixa desconhecida")
    audio = [f["index"] for f in faixas if f["codec_type"] == "audio"]
    if not audio:
        return SEM_FAIXA
    if not completo:
        return "Tem faixa de áudio"
    return SILENCIO if all(silenciosa(arquivo, i) for i in audio) else SOM


def assinatura(arquivo):
    info = arquivo.lstat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def mover(candidatos):
    from send2trash import send2trash
    total = 0
    for arquivo, original in candidatos:
        try:
            if arquivo.is_symlink() or assinatura(arquivo) != original:
                print("[Alterado, mantido]", arquivo)
                continue
            send2trash(str(arquivo))
            total += 1
            print("[Lixeira]", arquivo)
        except Exception as erro:
            print("[Falha ao mover]", arquivo, erro)
    return total


def main():
    janela = Tk()
    janela.withdraw()
    pasta = filedialog.askdirectory(title="Selecione a pasta de vídeos", mustexist=True)
    if not pasta:
        return
    completo = messagebox.askyesnocancel("Análise de áudio",
        "Verificar também as faixas silenciosas?\n\nSim — análise completa (mais lenta)"
        "\nNão — somente vídeos sem faixa de áudio\n\nVocê poderá revisar antes de excluir.")
    if completo is None:
        return
    for programa in (["ffprobe", "ffmpeg"] if completo else ["ffprobe"]):
        if not shutil.which(programa):
            messagebox.showerror("Programa ausente", f"{programa} não encontrado no PATH.")
            return
    raiz = Path(pasta).resolve()
    videos = []
    def avisar(erro):
        print("[Pasta ignorada]", erro)

    for pasta, subpastas, nomes in os.walk(raiz, onerror=avisar):
        base = Path(pasta)
        subpastas[:] = [s for s in subpastas if s.lower() not in {"$recycle.bin", ".trash"}
                        and not (base / s).is_symlink()
                        and not getattr(os.path, "isjunction", lambda p: False)(base / s)]
        videos.extend(base / n for n in nomes if Path(n).suffix.lower() in EXTENSOES)
    candidatos = []
    falhas = tamanho = sem_faixa = 0
    for i, arquivo in enumerate(videos, 1):
        print(f"[{i}/{len(videos)}] {arquivo.relative_to(raiz)}", flush=True)
        try:
            if arquivo.is_symlink() or not arquivo.is_file():
                raise ValueError("Link ou arquivo indisponível")
            original = assinatura(arquivo)
            motivo = analisar(arquivo, completo)
            print("  ", motivo)
            if motivo in (SEM_FAIXA, SILENCIO):
                candidatos.append((arquivo, original))
                tamanho += original[2]
                sem_faixa += motivo == SEM_FAIXA
        except Exception as erro:
            falhas += 1
            print("[Ignorado]", erro)
    resumo = (f"{len(videos)} vídeos encontrados. {falhas} ignorados.\n"
              f"Sem faixa de áudio: {sem_faixa}\n"
              + (f"Silêncio digital: {len(candidatos)-sem_faixa}\n" if completo else "")
              + f"Total selecionado: {len(candidatos)} ({tamanho / 1024**2:.2f} MiB)")
    print(resumo)
    if not candidatos:
        messagebox.showinfo("Análise concluída", resumo)
        return
    print("\nSelecionados para a Lixeira:")
    for arquivo, _ in candidatos:
        print(arquivo, flush=True)
    if messagebox.askyesno("Revisar exclusão", resumo +
            "\n\nConfira a lista no terminal. Enviar todos os selecionados à Lixeira?",
            default=messagebox.NO):
        enviados = mover(candidatos)
        messagebox.showinfo("Resultado", f"Enviados à Lixeira: {enviados} de {len(candidatos)}. Veja o terminal.")


if __name__ == "__main__":
    main()
