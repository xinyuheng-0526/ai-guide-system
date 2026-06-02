"""一键部署到阿里云 Windows 服务器"""
import paramiko
import time
import sys

SERVER = '121.40.231.238'
USER = 'administrator'
PASS = 'Xin060902!'

def run(ssh, cmd, desc=""):
    if desc:
        print(f"[...] {desc}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=300)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out.strip():
        print(out.strip())
    if err.strip() and 'WARNING' not in err.upper():
        print(f"  stderr: {err.strip()}")
    return out

def main():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(SERVER, username=USER, password=PASS, timeout=10)
    print(f"✓ 已连接 {SERVER}")

    # 1. 下载安装 Python
    run(ssh, 'powershell -Command "Invoke-WebRequest -Uri \'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe\' -OutFile \'C:\\python-installer.exe\'"', "下载 Python...")
    run(ssh, 'C:\\python-installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0', "安装 Python...")
    time.sleep(30)  # 等待安装完成
    run(ssh, 'refreshenv 2>nul & python --version', "验证 Python")

    # 2. 下载安装 Node.js
    run(ssh, 'powershell -Command "Invoke-WebRequest -Uri \'https://nodejs.org/dist/v20.15.0/node-v20.15.0-x64.msi\' -OutFile \'C:\\node-installer.msi\'"', "下载 Node.js...")
    run(ssh, 'msiexec /i C:\\node-installer.msi /quiet /norestart', "安装 Node.js...")
    time.sleep(30)
    run(ssh, 'refreshenv 2>nul & node --version', "验证 Node.js")

    # 3. 创建项目目录
    run(ssh, 'mkdir C:\\ai-guide-system 2>nul', "创建项目目录...")

    ssh.close()
    print("\n✓ 基础环境安装完成！")
    print("  下一步：上传项目文件")

if __name__ == '__main__':
    main()
