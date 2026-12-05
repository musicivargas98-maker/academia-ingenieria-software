# Módulo 4 — Terminal Linux/Bash, Git y GitHub profesional

**Semanas 1 (inicio) y 9–10 · Referentes:** MIT *Missing Semester* (Shell, Command-line environment, Version Control), *Pro Git*, GitHub Skills.
**Laboratorio asociado:** `lab06_wc.py` · **Proyecto 2** (clon de `wc`/`grep`)

> En Windows usa **Git Bash** (viene con Git for Windows) o **WSL2**. Los comandos de este módulo funcionan en ambos.

## 1. La terminal como herramienta de ingeniería
La GUI es buena para descubrir; la terminal es buena para **componer, automatizar y repetir**.

### 1.1 Anatomía de un comando
```
$ grep  -rn   "TODO"   src/
  │      │       │       └── argumento (dónde)
  │      │       └────────── argumento (qué)
  │      └────────────────── opciones (flags)
  └───────────────────────── programa
```
Ayuda: `man grep`, `grep --help`, `tldr grep`.

### 1.2 Sistema de archivos
```
/                    raíz
├── home/usuario     ~ (tu carpeta personal)
├── etc              configuración
├── var/log          registros
├── usr/bin          programas
└── tmp              temporales
```
Rutas **absolutas** (`/home/ana/x`) vs. **relativas** (`./x`, `../x`). En Git Bash, `C:\Users\Ana` es `/c/Users/Ana`.

### 1.3 Permisos
```
-rwxr-xr--  1 ana dev  2048 ene 3 script.sh
 │└┬┘└┬┘└┬┘
 │ │  │  └── otros: r--  (4)
 │ │  └───── grupo: r-x  (5)
 │ └──────── dueño: rwx  (7)
 └────────── tipo (- archivo, d directorio)
```
`chmod 754 script.sh` ≡ `chmod u=rwx,g=rx,o=r script.sh` (r=4, w=2, x=1).

## 2. Flujos, redirecciones y pipes — la filosofía Unix
Cada proceso tiene 3 flujos: **stdin (0)**, **stdout (1)**, **stderr (2)**.
```
          ┌───────────┐
 stdin ──►│  programa │──► stdout
          └───────────┘──► stderr
```
```bash
cmd > salida.txt          # stdout a archivo (sobrescribe)
cmd >> salida.txt         # añade
cmd 2> errores.txt        # stderr a archivo
cmd > todo.txt 2>&1       # ambos al mismo archivo
cmd < entrada.txt         # stdin desde archivo
cmd1 | cmd2               # stdout de cmd1 → stdin de cmd2
```
**Filosofía:** programas pequeños que hacen una cosa bien, conectados por texto.

### 2.1 Ejemplo: ¿cuáles son las IPs que más fallan?
```bash
grep " 500 " access.log | awk '{print $1}' | sort | uniq -c | sort -nr | head -5
#   1) filtra las líneas con error 500
#   2) extrae la primera columna (IP)
#   3) ordena, 4) cuenta repetidos, 5) ordena por frecuencia, 6) top 5
```

## 3. Herramientas de texto esenciales
| Herramienta | Uso | Ejemplo |
|---|---|---|
| `grep` | Buscar patrones | `grep -rniE "error|fail" logs/` |
| `sed` | Sustituir/transformar | `sed 's/foo/bar/g' f` |
| `awk` | Procesar columnas | `awk -F, '{s+=$3} END{print s}' ventas.csv` |
| `sort`, `uniq` | Ordenar/contar | `sort f \| uniq -c` |
| `cut`, `tr` | Cortar/traducir | `cut -d: -f1 /etc/passwd` |
| `wc` | Contar | `wc -l *.py` |
| `find` | Buscar archivos | `find . -name "*.py" -mtime -7` |
| `xargs` | Convertir stdin en argumentos | `find . -name "*.pyc" \| xargs rm` |
| `head`/`tail` | Inicio/final | `tail -f app.log` |
| `jq` | JSON | `curl -s api \| jq '.items[].id'` |

Regex básica: `.` cualquiera · `*` 0+ · `+` 1+ · `?` 0/1 · `^` inicio · `$` fin · `[abc]` · `\d` · `( | )`.

## 4. Scripting en Bash
```bash
#!/usr/bin/env bash
set -euo pipefail       # -e: aborta ante error, -u: variable sin definir falla, pipefail: error en pipes

origen="${1:?uso: $0 <directorio>}"      # argumento obligatorio
destino="backup_$(date +%Y%m%d).tar.gz"

if [[ ! -d "$origen" ]]; then
    echo "no existe: $origen" >&2
    exit 1
fi

tar -czf "$destino" "$origen"
echo "creado $destino ($(du -h "$destino" | cut -f1))"

for f in "$origen"/*.log; do
    [[ -e "$f" ]] || continue
    gzip -k "$f"
done
```
Reglas: **siempre** entrecomilla variables (`"$var"`), usa `[[ ]]`, comprueba errores, no parsees `ls`. Cuando el script supere ~50 líneas o necesite estructuras de datos → Python.

## 5. Git: el modelo mental correcto

### 5.1 Tres áreas y un grafo
```
 Working Directory ──git add──► Staging Area ──git commit──► Repositorio local ──git push──► Remoto (GitHub)
       ▲                                                           │
       └───────────────────── git restore / checkout ◄────────────┘
```
Un **commit** es una *foto* del proyecto + puntero(s) a su(s) padre(s). Una **rama** es solo un puntero móvil a un commit; `HEAD` indica dónde estás.
```
          main
            ▼
 A ◄── B ◄── C
              ╲
               D ◄── E        ← feature/login
                     ▲
                    HEAD
```

### 5.2 Flujo diario
```bash
git switch -c feature/buscar-por-fecha     # 1. rama nueva desde main actualizada
# ... editar, probar ...
git status
git diff
git add -p                                 # 2. añade por trozos, revisando
git commit -m "Add date filter to list command"
git push -u origin feature/buscar-por-fecha
# 3. abrir Pull Request en GitHub
```
### 5.3 Buenos commits
- **Atómicos:** un cambio lógico por commit.
- **Mensaje:** línea de resumen ≤ 50 caracteres, modo imperativo, sin punto; opcional línea en blanco y cuerpo explicando el *por qué*.
- Convención opcional *Conventional Commits*: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
```
fix: reject negative amounts in Ledger.add

Negative values silently produced a wrong balance. Validate at the
boundary and raise ValueError. Adds regression test.
```
### 5.4 `.gitignore`
```
__pycache__/
*.pyc
.venv/
.env
.vscode/
*.egg-info/
.coverage
```
**Nunca** subas secretos. Si subes uno: **rótalo** (cambia la clave), no basta con borrar el commit.

### 5.5 Merge vs. rebase
```
Merge:                         Rebase:
A─B─C──────M  main             A─B─C─D'─E'  feature (reaplicado sobre main)
    \     /
     D───E   feature
```
- **Merge**: conserva la historia real, crea commit de unión.
- **Rebase**: historia lineal; reescribe commits. **Regla de oro:** no reescribas commits que otros ya descargaron.
- `git pull --rebase` mantiene tu rama local lineal.

### 5.6 Conflictos
```
<<<<<<< HEAD
tu versión
=======
la versión entrante
>>>>>>> feature/x
```
Pasos: abre el archivo → decide el resultado final → elimina los marcadores → `git add archivo` → `git merge --continue` (o `git rebase --continue`) → corre los tests.

### 5.7 Deshacer cosas (de menos a más peligroso)
| Situación | Comando |
|---|---|
| Descartar cambios no añadidos | `git restore archivo` |
| Quitar del staging | `git restore --staged archivo` |
| Cambiar el último mensaje (no publicado) | `git commit --amend` |
| Deshacer commit conservando cambios | `git reset --soft HEAD~1` |
| Deshacer un commit **ya publicado** | `git revert <sha>` |
| Recuperar "perdido" | `git reflog` + `git switch -c rescate <sha>` |
| Guardar trabajo a medias | `git stash` / `git stash pop` |

### 5.8 `git bisect`: encuentra el commit culpable
```bash
git bisect start
git bisect bad                 # el commit actual falla
git bisect good v1.0.0         # esta versión funcionaba
# Git hace checkout a la mitad; pruebas y marcas good/bad hasta hallarlo (búsqueda binaria: log2 n pasos)
git bisect reset
```

## 6. GitHub profesional
### 6.1 Flujo con Pull Requests
```
fork/clone → rama → commits → push → PR → CI + revisión → ajustes → squash/merge → borrar rama
```
Un buen PR: título claro, descripción (qué/por qué/cómo probar), cambios pequeños, tests, capturas, enlaza issue (`Closes #12`).

### 6.2 Autenticación
```bash
ssh-keygen -t ed25519 -C "tu@correo.com"
cat ~/.ssh/id_ed25519.pub     # pega la PÚBLICA en GitHub → Settings → SSH keys
ssh -T git@github.com
```
### 6.3 Repositorio profesional mínimo
```
mi-proyecto/
├── README.md        (qué es, instalación, uso, ejemplos, cómo testear)
├── LICENSE
├── .gitignore
├── src/ o paquete/
├── tests/
└── .github/workflows/ci.yml
```
CI mínima:
```yaml
name: tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python -m unittest discover -v
```
### 6.4 Protección de `main`
Activa: PRs obligatorios, CI verde requerida, sin push directo (aunque trabajes solo: crea el hábito).

## 7. Entorno de desarrollo en Windows
- **Windows Terminal** con perfiles PowerShell/Git Bash/Ubuntu.
- **WSL2:** `wsl --install` en PowerShell de administrador (Fase 3 lo necesitará).
- **VS Code:** terminal integrada (`Ctrl+ñ`/`Ctrl+\``), Source Control, depurador de Python.
- Fin de línea: `git config --global core.autocrlf true` en Windows.
- Config inicial:
```bash
git config --global user.name  "Tu Nombre"
git config --global user.email "tu@correo.com"
git config --global init.defaultBranch main
git config --global pull.rebase true
```

## 8. Errores comunes vs. criterio de ingeniero
| Error común | Criterio de ingeniero |
|---|---|
| `git add .` sin mirar | `git status` + `git add -p` |
| Commits "cambios", "fix", "asdf" | Mensajes que explican el motivo |
| Commit gigante al final de la semana | Commits pequeños y frecuentes |
| Trabajar directo en `main` | Rama por tarea + PR |
| `git push --force` a ramas compartidas | `--force-with-lease` solo en tu rama, o nunca |
| Subir `.env`/claves | `.gitignore` + rotar secretos si ocurre |
| `rm -rf $VAR/` con variable vacía | `set -u`, comprobar antes, entrecomillar |
| Scripts sin `set -euo pipefail` | Fallar temprano y ruidosamente |

## 9. Ejercicios guiados
1. Crea un repo, 5 commits atómicos, una rama y un merge con conflicto provocado. Resuélvelo.
2. Dado `access.log` (genéralo con un script), encuentra: top 5 IPs, % de códigos 5xx, hora pico.
3. Escribe un script Bash que haga backup comprimido y rote los 5 más recientes.
4. Usa `git bisect` en un repo de práctica con un bug introducido a propósito.

## 10. Preguntas de entrevista técnica
1. Explica la diferencia entre `git merge` y `git rebase`. ¿Cuándo usar cada uno?
2. ¿Qué hace `git reset --hard` y por qué es peligroso? ¿Cómo recuperar con `reflog`?
3. ¿Qué es `HEAD` detached?
4. ¿Cómo se ordenan los procesos de una pipeline respecto a `stdout` y `stderr`?
5. ¿Qué significa el permiso `755`?
6. Escribe un one-liner para contar líneas únicas de un archivo ignorando mayúsculas.
7. ¿Qué diferencia hay entre `>` y `>>`, y entre `|` y `&&`?
8. Explica qué es un proceso en segundo plano (`&`) y cómo traerlo con `fg`.

**Anterior:** [modulo_03.md](modulo_03.md) · **Fin de Fase 1** → vuelve a [README_FASE.md](README_FASE.md) y completa la evaluación de cierre.
