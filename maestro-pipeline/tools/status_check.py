#!/usr/bin/env python3
"""
Status Check Tool - Verifica saúde do sistema Maestro Pipeline
"""
import os
import sys
import json
import subprocess
import psutil
from datetime import datetime
from pathlib import Path

# Adiciona src ao path para imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def check_system_requirements():
    """Verifica pré-requisitos do sistema"""
    print("🔍 Verificando pré-requisitos...")
    
    results = {}
    
    # Python version
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    results["python"] = {
        "version": python_version,
        "ok": sys.version_info >= (3, 9),
        "requirement": "3.9+"
    }
    
    # Java version
    try:
        java_result = subprocess.run(["java", "-version"], 
                                   capture_output=True, text=True, timeout=10)
        java_version = java_result.stderr.split('"')[1] if '"' in java_result.stderr else "Unknown"
        java_major = int(java_version.split('.')[0]) if java_version != "Unknown" else 0
        results["java"] = {
            "version": java_version,
            "ok": java_major >= 11,
            "requirement": "11+"
        }
    except (subprocess.TimeoutExpired, FileNotFoundError, IndexError, ValueError):
        results["java"] = {
            "version": "Not found",
            "ok": False,
            "requirement": "11+"
        }
    
    # Audiveris JAR
    audiveris_path = Path("audiveris-latest.jar")
    results["audiveris"] = {
        "found": audiveris_path.exists(),
        "size": f"{audiveris_path.stat().st_size / 1024 / 1024:.1f}MB" if audiveris_path.exists() else "N/A",
        "ok": audiveris_path.exists()
    }
    
    # .env file
    env_path = Path(".env")
    results["config"] = {
        "found": env_path.exists(),
        "ok": env_path.exists()
    }
    
    # Service account
    service_account_path = Path("service_account.json")
    results["service_account"] = {
        "found": service_account_path.exists(),
        "ok": service_account_path.exists()
    }
    
    # Print results
    for component, info in results.items():
        status = "✅" if info.get("ok", info.get("found", False)) else "❌"
        if component == "python":
            print(f"{status} Python: {info['version']} (required: {info['requirement']})")
        elif component == "java":
            print(f"{status} Java: {info['version']} (required: {info['requirement']})")
        elif component == "audiveris":
            print(f"{status} Audiveris: {'Found' if info['found'] else 'Not found'} ({info['size']})")
        elif component == "config":
            print(f"{status} Configuration: {'.env file found' if info['found'] else '.env file missing'}")
        elif component == "service_account":
            print(f"{status} Google Credentials: {'Found' if info['found'] else 'service_account.json missing'}")
    
    return all(info.get("ok", info.get("found", False)) for info in results.values())

def check_dependencies():
    """Verifica dependências Python"""
    print("\n📦 Verificando dependências Python...")
    
    required_packages = [
        "boto3", "google-generativeai", "gspread", 
        "PyMuPDF", "opencv-python", "music21", 
        "scikit-learn", "pandas", "python-dotenv"
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Para instalar dependências faltando:")
        print(f"pip install {' '.join(missing)}")
        return False
    
    return True

def check_directories():
    """Verifica estrutura de diretórios"""
    print("\n📁 Verificando estrutura de diretórios...")
    
    required_dirs = [
        "src", "tests", "logs", "output", "temp", 
        "data", "docs", "tools"
    ]
    
    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"✅ {dir_name}/")
        else:
            print(f"❌ {dir_name}/ (criando...)")
            dir_path.mkdir(exist_ok=True)
    
    return True

def check_aws_connection():
    """Verifica conexão AWS"""
    print("\n🌐 Verificando conexão AWS...")
    
    try:
        result = subprocess.run(["aws", "sts", "get-caller-identity"], 
                              capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            identity = json.loads(result.stdout)
            print(f"✅ AWS conectado como: {identity.get('Arn', 'Unknown')}")
            return True
        else:
            print(f"❌ AWS erro: {result.stderr}")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"❌ AWS não disponível: {e}")
        return False

def check_system_resources():
    """Verifica recursos do sistema"""
    print("\n💻 Verificando recursos do sistema...")
    
    # CPU
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()
    print(f"🖥️  CPU: {cpu_count} cores, {cpu_percent}% uso atual")
    
    # Memory
    memory = psutil.virtual_memory()
    memory_gb = memory.total / 1024 / 1024 / 1024
    memory_used_percent = memory.percent
    print(f"💾 RAM: {memory_gb:.1f}GB total, {memory_used_percent}% em uso")
    
    # Disk
    disk = psutil.disk_usage('.')
    disk_gb = disk.total / 1024 / 1024 / 1024
    disk_free_gb = disk.free / 1024 / 1024 / 1024
    disk_used_percent = (disk.used / disk.total) * 100
    print(f"💽 Disco: {disk_gb:.1f}GB total, {disk_free_gb:.1f}GB livres ({disk_used_percent:.1f}% usado)")
    
    # Recommendations
    warnings = []
    if memory_gb < 4:
        warnings.append("⚠️  RAM baixa: recomendado 4GB+ para processamento")
    if disk_free_gb < 5:
        warnings.append("⚠️  Pouco espaço em disco: recomendado 5GB+ livres")
    if cpu_percent > 80:
        warnings.append("⚠️  CPU alta: aguarde antes de processar lotes grandes")
    
    for warning in warnings:
        print(warning)
    
    return len(warnings) == 0

def check_recent_activity():
    """Verifica atividade recente do sistema"""
    print("\n📊 Verificando atividade recente...")
    
    # Logs recentes
    logs_dir = Path("logs")
    if logs_dir.exists():
        log_files = list(logs_dir.glob("*.log"))
        if log_files:
            latest_log = max(log_files, key=lambda f: f.stat().st_mtime)
            log_age = datetime.now().timestamp() - latest_log.stat().st_mtime
            log_size = latest_log.stat().st_size / 1024  # KB
            print(f"📄 Último log: {latest_log.name} ({log_size:.1f}KB, há {log_age/3600:.1f}h)")
        else:
            print("📄 Nenhum log encontrado")
    
    # Output files
    output_dir = Path("output")
    if output_dir.exists():
        xml_files = list(output_dir.glob("*.mxl"))
        if xml_files:
            latest_xml = max(xml_files, key=lambda f: f.stat().st_mtime)
            xml_age = datetime.now().timestamp() - latest_xml.stat().st_mtime
            print(f"🎵 Último XML: {latest_xml.name} (há {xml_age/3600:.1f}h)")
            print(f"🎵 Total XMLs: {len(xml_files)} arquivos")
        else:
            print("🎵 Nenhum XML gerado ainda")
    
    # Temp files
    temp_dir = Path("temp")
    if temp_dir.exists():
        temp_files = list(temp_dir.glob("*"))
        temp_size = sum(f.stat().st_size for f in temp_files if f.is_file()) / 1024 / 1024  # MB
        print(f"🗂️  Arquivos temporários: {len(temp_files)} arquivos ({temp_size:.1f}MB)")
        if temp_size > 100:
            print("⚠️  Considere limpar arquivos temporários: python tools/cleanup.py")

def generate_summary():
    """Gera resumo do status"""
    print("\n" + "="*60)
    print("📋 RESUMO DO STATUS")
    print("="*60)
    
    # Run all checks
    requirements_ok = check_system_requirements()
    dependencies_ok = check_dependencies() 
    directories_ok = check_directories()
    aws_ok = check_aws_connection()
    resources_ok = check_system_resources()
    check_recent_activity()
    
    print("\n🎯 RESULTADO GERAL:")
    
    if all([requirements_ok, dependencies_ok, directories_ok]):
        if aws_ok:
            print("✅ Sistema PRONTO para processamento completo")
            print("💡 Execute: python run_pipeline.py --batch-size 10 --test")
        else:
            print("🟡 Sistema pronto para testes locais (AWS não configurado)")
            print("💡 Execute: python run_pipeline.py --batch-size 5 --no-s3-upload")
    else:
        print("❌ Sistema NÃO PRONTO - corrija problemas acima primeiro")
        print("💡 Execute: python setup.py")
    
    if not resources_ok:
        print("⚠️  Recursos limitados - use batch sizes menores")

def main():
    """Função principal"""
    print("🔧 Maestro Pipeline - Verificação de Status do Sistema")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if "--summary" in sys.argv:
        generate_summary()
    elif "--resources" in sys.argv:
        check_system_resources()
    else:
        # Quick check
        print("\n🚀 Verificação rápida...")
        requirements_ok = check_system_requirements()
        if requirements_ok:
            print("\n✅ Sistema básico OK - use --summary para verificação completa")
        else:
            print("\n❌ Problemas encontrados - use --summary para detalhes")

if __name__ == "__main__":
    main()