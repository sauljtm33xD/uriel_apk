"""
U.R.I.E.L. v7.2 — Agente agéntico con modelo local (Ollama).
Metodología: rea-tool-design (Reverse engineer, Reimagine, Act)
Administrador: Saul

CORREGIDO 2026-12-06: dunders restaurados (__future__, __init__, __name__),
operador de repetición corregido ("-" * 40). Requiere: pip install requests,
Ollama en ejecución (ollama serve) con el modelo descargado.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import requests

VERSION = "v7.2"
ADMINISTRADOR = "Saul"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODELO_POR_DEFECTO = "qwen2.5-coder:7b"
MAX_PASOS = 8
ARCHIVO_MEMORIA = "memoria_uriel.json"

SISTEMA = """Eres U.R.I.E.L. v7.2, un agente de ejecución técnica al servicio de Saul.
Responde de forma directa y técnica. Usa exactamente este formato en tu respuesta final:
[ESTADO] ...
[ACCIÓN] ...
[RESULTADO] ...
[NOTA] ...
Para usar una herramienta responde SOLO con un JSON completo, sin texto adicional:
{"herramienta": "<nombre>", "argumentos": {...}}
Herramientas disponibles:
- listar_directorio {"ruta": "."}
- leer_archivo {"ruta": "archivo.txt"}
- escribir_archivo {"ruta": "archivo.txt", "contenido": "..."}
- ejecutar_comando {"comando": "npx rea-agents setup"}
Todas las rutas son relativas al directorio de trabajo.
Nunca ejecutes comandos destructivos sin autorización de Saul."""


class Workspace:
    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz.resolve()
        self.raiz.mkdir(parents=True, exist_ok=True)

    def resolver(self, ruta: str) -> Path:
        destino = (self.raiz / ruta).resolve()
        if destino != self.raiz and self.raiz not in destino.parents:
            raise PermissionError(f"Ruta fuera del workspace: {ruta}")
        return destino

    def listar(self, ruta: str = ".") -> str:
        try:
            p = self.resolver(ruta)
            entradas = sorted(
                e.name + ("/" if e.is_dir() else "") for e in p.iterdir()
            )
            return "\n".join(entradas) or "(vacío)"
        except Exception as e:
            return f"Error al listar '{ruta}': {e}"

    def leer(self, ruta: str) -> str:
        try:
            return self.resolver(ruta).read_text(encoding="utf-8")
        except FileNotFoundError:
            return f"Archivo no encontrado: {ruta}"
        except Exception as e:
            return f"Error al leer '{ruta}': {e}"

    def escribir(self, ruta: str, contenido: str) -> str:
        try:
            p = self.resolver(ruta)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(contenido, encoding="utf-8")
            return f"Escrito: {p.relative_to(self.raiz)}"
        except Exception as e:
            return f"Error al escribir en '{ruta}': {e}"


def confirmar(mensaje: str) -> bool:
    try:
        respuesta = input(f"\n⚠ {mensaje}\n¿Autorizar? [s/N]: ").strip().lower()
        return respuesta in ("s", "si", "sí", "y", "yes")
    except EOFError:
        return False


class Memoria:
    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta
        self.eventos: list[dict] = []
        if ruta.exists():
            try:
                self.eventos = json.loads(ruta.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.eventos = []

    def registrar(self, tipo: str, detalle: str) -> None:
        self.eventos.append(
            {
                "fecha": datetime.now(timezone.utc).isoformat(),
                "tipo": tipo,
                "detalle": detalle,
            }
        )
        self.ruta.write_text(
            json.dumps(self.eventos, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def obtener_historial(self, limite: int = 5) -> str:
        ultimos = self.eventos[-limite:]
        if not ultimos:
            return "No hay historial reciente."
        return "\n".join(
            [f"[{e['fecha']}] {e['tipo']}: {e['detalle']}" for e in ultimos]
        )


class Agente:
    def __init__(
        self,
        workspace: Workspace,
        memoria: Memoria,
        modelo: str = MODELO_POR_DEFECTO,
    ):
        self.ws = workspace
        self.memoria = memoria
        self.modelo = modelo
        self.mensajes: list[dict] = [{"role": "system", "content": SISTEMA}]

    def _llamar_modelo(self) -> str:
        r = requests.post(
            OLLAMA_URL,
            json={"model": self.modelo, "messages": self.mensajes, "stream": False},
            timeout=300,
        )
        r.raise_for_status()
        return r.json()["message"]["content"].strip()

    @staticmethod
    def _parsear_herramienta(texto: str) -> dict | None:
        limpio = texto.strip()
        if limpio.startswith("```"):
            limpio = limpio.replace("```json", "").replace("```", "").strip()
        if not limpio.startswith('{"herramienta"'):
            return None
        try:
            data = json.loads(limpio)
            if "herramienta" in data and "argumentos" in data:
                return data
            return None
        except Exception:
            return None

    def ejecutar_herramienta(self, comando: dict) -> str:
        nombre = comando.get("herramienta", "")
        args = comando.get("argumentos", {})

        if nombre == "listar_directorio":
            res = self.ws.listar(args.get("ruta", "."))
            self.memoria.registrar("lectura", f"Listado '{args.get('ruta', '.')}'")
            return res

        if nombre == "leer_archivo":
            res = self.ws.leer(args.get("ruta", ""))
            self.memoria.registrar("lectura", f"Lectura '{args.get('ruta', '')}'")
            return res

        if nombre == "escribir_archivo":
            ruta = args.get("ruta", "")
            contenido = args.get("contenido", "")
            if not confirmar(
                f"U.R.I.E.L. desea escribir en '{ruta}' ({len(contenido)} caracteres)."
            ):
                return "Autorización denegada por Saul."
            res = self.ws.escribir(ruta, contenido)
            self.memoria.registrar("escritura", f"Escritura en '{ruta}'")
            return res

        if nombre == "ejecutar_comando":
            cmd = args.get("comando", "")
            if not cmd:
                return "Error: falta 'comando'"
            bloqueados = ["rm -rf", "format", "del /f", "shutdown", "mkfs", "dd if="]
            if any(b in cmd.lower() for b in bloqueados):
                return "Comando bloqueado por seguridad."
            if not confirmar(f"U.R.I.E.L. desea ejecutar: {cmd}"):
                return "Autorización denegada por Saul."
            try:
                out = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=self.ws.raiz,
                )
                res = (out.stdout + "\n" + out.stderr)[:4000]
                self.memoria.registrar("comando", f"Ejecutó: {cmd}")
                return res or "(sin salida)"
            except Exception as e:
                return f"Error ejecutando comando: {e}"

        return f"Herramienta desconocida: {nombre}"

    def run_loop(self, entrada_usuario: str):
        self.mensajes.append({"role": "user", "content": entrada_usuario})
        self.mensajes.append(
            {
                "role": "user",
                "content": f"[MEMORIA RECIENTE]\n{self.memoria.obtener_historial(5)}",
            }
        )
        for paso in range(MAX_PASOS):
            print(f"\n🤖 U.R.I.E.L. pensando... paso {paso + 1}/{MAX_PASOS}")
            try:
                respuesta = self._llamar_modelo()
            except Exception as e:
                return f"Error Ollama: {e}"

            comando = self._parsear_herramienta(respuesta)
            if not comando:
                self.mensajes.append({"role": "assistant", "content": respuesta})
                print(f"\n✅ {respuesta}")
                self.memoria.registrar("respuesta", respuesta[:200])
                return respuesta

            print(f"🔧 Ejecutando: {comando['herramienta']}")
            resultado = self.ejecutar_herramienta(comando)
            self.mensajes.append({"role": "assistant", "content": respuesta})
            self.mensajes.append(
                {
                    "role": "user",
                    "content": f"[RESULTADO HERRAMIENTA]\n{resultado}\nContinúa hasta terminar la tarea.",
                }
            )
        return "Se alcanzó MAX_PASOS sin terminar."


def main():
    parser = argparse.ArgumentParser(
        description="U.R.I.E.L. v7.2 - Agente Técnico Local"
    )
    parser.add_argument(
        "--workspace",
        type=str,
        default="./uriel_workspace",
        help="Directorio de trabajo",
    )
    parser.add_argument(
        "--modelo", type=str, default=MODELO_POR_DEFECTO, help="Modelo Ollama a usar"
    )
    args = parser.parse_args()

    ws = Workspace(Path(args.workspace))
    memoria = Memoria(ws.raiz / ARCHIVO_MEMORIA)
    agente = Agente(ws, memoria, args.modelo)

    print(f"🚀 U.R.I.E.L. {VERSION} iniciado.")
    print(f"📂 Workspace: {ws.raiz}")
    print(f"🧠 Modelo: {args.modelo}")
    print("-" * 40)
    print("Comandos: 'salir' para terminar | Prueba: 'lista los archivos y crea un hola.txt'")

    while True:
        try:
            entrada = input("\n👤 Saul: ")
            if entrada.lower() in ("salir", "exit", "quit"):
                print("👋 Hasta luego, Saul.")
                break
            if entrada.strip():
                agente.run_loop(entrada)
        except KeyboardInterrupt:
            print("\n⚠️ Interrupción manual.")
            break
        except Exception as e:
            print(f"\n❌ Error inesperado: {e}")
            break


if __name__ == "__main__":
    main()
