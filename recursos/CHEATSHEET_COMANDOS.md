# Cheatsheet de Comandos Esenciales

## Terminal / Bash (Git Bash, WSL, Linux, macOS)
```bash
pwd                       # directorio actual
ls -la                    # listar con detalles y ocultos
cd ruta/ ; cd .. ; cd ~   # navegar
mkdir -p a/b/c            # crear carpetas anidadas
cp -r origen destino      # copiar recursivo
mv a b                    # mover/renombrar
rm -rf carpeta/           # borrar (¡sin papelera!)
cat archivo.txt           # imprimir
less archivo.txt          # paginar
head -n 20 f ; tail -n 20 f ; tail -f log   # inicio/final/seguir
grep -rn "texto" .        # buscar recursivo con nº de línea
grep -i -E "a|b" f        # sin mayúsculas, regex extendida
find . -name "*.py" -type f
wc -l archivo             # contar líneas
sort | uniq -c | sort -nr # frecuencias
cmd1 | cmd2               # pipe
cmd > out.txt ; cmd >> out.txt ; cmd 2> err.txt ; cmd &> todo.txt
chmod +x script.sh        # permiso de ejecución
ps aux | grep python ; kill -9 PID
export VAR=valor ; echo "$VAR"
history | grep git
```

## PowerShell (Windows)
```powershell
Get-Location ; Get-ChildItem -Force
Select-String -Path *.py -Pattern "TODO"
Get-Content archivo.txt -Tail 20 -Wait
Get-Process | Sort-Object CPU -Descending | Select-Object -First 5
$env:PATH
```

## Git
```bash
git init ; git clone URL
git status ; git diff ; git diff --staged
git add -p                         # añadir por trozos
git commit -m "Add feature X"
git log --oneline --graph --all
git switch -c feature/x            # crear rama
git switch main ; git merge feature/x
git rebase main                    # reubicar rama
git stash ; git stash pop
git restore archivo ; git restore --staged archivo
git reset --soft HEAD~1            # deshacer commit, conservar cambios
git revert COMMIT                  # deshacer con nuevo commit (seguro)
git bisect start / good / bad      # buscar commit que introdujo un bug
git remote -v ; git push -u origin feature/x ; git pull --rebase
git tag v1.0.0 ; git push --tags
git reflog                         # red de seguridad
```

## Python
```bash
python -m venv .venv
.venv\Scripts\activate           # Windows (PowerShell)
source .venv/bin/activate        # Linux/macOS/Git Bash
pip install -r requirements.txt ; pip freeze > requirements.txt
python -m unittest -v            # tests estándar
python -m pytest -q              # si tienes pytest
python -m cProfile -s cumtime script.py
python -m timeit "sum(range(1000))"
```
```python
squares = [x*x for x in range(10) if x % 2 == 0]
d = {k: v for k, v in pairs}
from collections import Counter, defaultdict, deque
import heapq, bisect, itertools, functools, json, csv, pathlib
@functools.lru_cache(maxsize=None)
with open("f.txt", encoding="utf-8") as f: ...
```

## JavaScript / TypeScript / Node
```bash
node -v ; npm init -y ; npm install pkg ; npm run test
npx tsc --init ; npx tsc --noEmit
```
```ts
type User = { id: number; name: string; email?: string };
interface Repo<T> { get(id: number): Promise<T | undefined> }
const ids = users.map(u => u.id).filter(Boolean);
const res = await fetch(url, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(data) });
```

## SQL (PostgreSQL)
```sql
SELECT c.name, COUNT(*) AS n, SUM(o.total) AS revenue
FROM orders o JOIN customers c ON c.id = o.customer_id
WHERE o.created_at >= now() - interval '30 days'
GROUP BY c.name HAVING COUNT(*) > 3
ORDER BY revenue DESC LIMIT 10;

WITH ventas AS (SELECT customer_id, SUM(total) t FROM orders GROUP BY 1)
SELECT * FROM ventas WHERE t > 1000;

SELECT name, total,
       RANK() OVER (PARTITION BY region ORDER BY total DESC) AS pos
FROM sales;

CREATE INDEX CONCURRENTLY idx_orders_customer ON orders (customer_id);
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
BEGIN; UPDATE accounts SET bal = bal - 100 WHERE id = 1; COMMIT;
```

## Docker
```bash
docker build -t app:1.0 .
docker run --rm -it -p 8080:80 -v "$PWD":/app --name web app:1.0
docker ps -a ; docker logs -f web ; docker exec -it web sh
docker stop web ; docker rm web ; docker image prune
docker compose up -d --build ; docker compose down -v ; docker compose logs -f
```
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER 1000
CMD ["python", "main.py"]
```

## Red y diagnóstico
```bash
curl -i https://example.com ; curl -X POST -d '{"a":1}' -H "Content-Type: application/json" URL
ping host ; nslookup dominio ; traceroute host
ss -tulpn          # puertos en escucha (Linux)
netstat -ano       # puertos en Windows
strace -f ./prog   # llamadas al sistema (Linux)
```
