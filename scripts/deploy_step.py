import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('121.40.231.238', username='administrator', password='Xin060902!', timeout=10)

def run(cmd, desc=""):
    if desc: print(f"[...] {desc}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=120)
    out = stdout.read().decode('ascii', errors='ignore').strip()
    err = stderr.read().decode('ascii', errors='ignore').strip()
    if out: print(out[:500])
    if err: print(f"ERR: {err[:300]}")
    return out

# Check zip
run('if exist "C:\\Users\\Administrator\\Desktop\\deploy.zip" (echo ZIP_OK) else (echo ZIP_NO)')

# Extract
run('powershell -Command "Expand-Archive -LiteralPath \'C:\\Users\\Administrator\\Desktop\\deploy.zip\' -DestinationPath \'C:\\ai-guide-system\' -Force"', "解压...")

# Check result
run('dir /b "C:\\ai-guide-system"', "查看文件...")

# Install Python deps
run('pip install -r "C:\\ai-guide-system\\backend\\requirements.txt"', "安装 Python 依赖...")

# Install frontend deps
run('cd "C:\\ai-guide-system\\frontend" && npm install', "安装前端依赖...")

ssh.close()
print("DONE")
