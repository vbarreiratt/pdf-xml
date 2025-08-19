#!/usr/bin/env python3
"""
Cleanup Tool - Limpa arquivos temporários e organiza o projeto
"""
import os
import shutil
import argparse
from datetime import datetime, timedelta
from pathlib import Path

def clean_temp_files(aggressive=False):
    """Remove arquivos temporários"""
    print("🧹 Limpando arquivos temporários...")
    
    temp_dir = Path("temp")
    if not temp_dir.exists():
        print("📁 Diretório temp/ não existe")
        return 0
    
    removed_count = 0
    removed_size = 0
    
    # Padrões de arquivos para remover
    patterns = [
        "*.omr",          # Arquivos Audiveris
        "*.log",          # Logs temporários
        "*.tmp",          # Temporários gerais
        "*.temp",         # Temporários alternativos
        "*.pdf",          # PDFs temporários (se aggressive=True)
    ]
    
    if not aggressive:
        patterns.remove("*.pdf")  # Manter PDFs em modo normal
    
    for pattern in patterns:
        for file_path in temp_dir.glob(pattern):
            if file_path.is_file():
                file_size = file_path.stat().st_size
                file_path.unlink()
                removed_count += 1
                removed_size += file_size
                print(f"🗑️  Removido: {file_path.name}")
    
    # Remove diretórios vazios
    for dir_path in temp_dir.glob("*"):
        if dir_path.is_dir() and not any(dir_path.iterdir()):
            dir_path.rmdir()
            print(f"📂 Removido diretório vazio: {dir_path.name}")
    
    removed_size_mb = removed_size / 1024 / 1024
    print(f"✅ Removidos {removed_count} arquivos ({removed_size_mb:.1f}MB)")
    return removed_count

def clean_old_logs(days=7):
    """Remove logs antigos"""
    print(f"📄 Limpando logs com mais de {days} dias...")
    
    logs_dir = Path("logs")
    if not logs_dir.exists():
        print("📁 Diretório logs/ não existe")
        return 0
    
    cutoff_date = datetime.now() - timedelta(days=days)
    removed_count = 0
    
    for log_file in logs_dir.glob("*.log"):
        if log_file.name == "latest.log":
            continue  # Nunca remove o log atual
            
        file_mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
        if file_mtime < cutoff_date:
            log_file.unlink()
            removed_count += 1
            print(f"🗑️  Removido log antigo: {log_file.name}")
    
    print(f"✅ Removidos {removed_count} logs antigos")
    return removed_count

def organize_output_files():
    """Organiza arquivos de output por data"""
    print("📊 Organizando arquivos de output...")
    
    output_dir = Path("output")
    if not output_dir.exists():
        print("📁 Diretório output/ não existe")
        return 0
    
    # Cria subdiretórios por data
    xml_files = list(output_dir.glob("*.mxl"))
    organized_count = 0
    
    for xml_file in xml_files:
        # Pega data de modificação
        file_date = datetime.fromtimestamp(xml_file.stat().st_mtime)
        date_dir = output_dir / file_date.strftime("%Y-%m-%d")
        
        # Cria diretório se não existe
        date_dir.mkdir(exist_ok=True)
        
        # Move arquivo se não está na pasta da data
        if xml_file.parent != date_dir:
            new_path = date_dir / xml_file.name
            if not new_path.exists():  # Evita sobrescrever
                xml_file.rename(new_path)
                organized_count += 1
                print(f"📦 Movido: {xml_file.name} → {date_dir.name}/")
    
    print(f"✅ {organized_count} arquivos organizados por data")
    return organized_count

def remove_empty_directories():
    """Remove diretórios vazios"""
    print("📂 Removendo diretórios vazios...")
    
    removed_count = 0
    base_dirs = ["output", "temp", "data", "logs"]
    
    for base_dir in base_dirs:
        base_path = Path(base_dir)
        if not base_path.exists():
            continue
            
        # Remove diretórios vazios recursivamente
        for dir_path in sorted(base_path.rglob("*"), reverse=True):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                dir_path.rmdir()
                removed_count += 1
                print(f"📂 Removido diretório vazio: {dir_path}")
    
    print(f"✅ {removed_count} diretórios vazios removidos")
    return removed_count

def clean_cache_files():
    """Remove arquivos de cache Python e outros"""
    print("🧹 Limpando arquivos de cache...")
    
    removed_count = 0
    
    # Cache Python
    for cache_dir in Path(".").rglob("__pycache__"):
        shutil.rmtree(cache_dir)
        removed_count += 1
        print(f"🗑️  Removido: {cache_dir}")
    
    # Arquivos .pyc
    for pyc_file in Path(".").rglob("*.pyc"):
        pyc_file.unlink()
        removed_count += 1
        print(f"🗑️  Removido: {pyc_file}")
    
    # Arquivos .DS_Store (macOS)
    for ds_store in Path(".").rglob(".DS_Store"):
        ds_store.unlink()
        removed_count += 1
        print(f"🗑️  Removido: {ds_store}")
    
    print(f"✅ {removed_count} arquivos de cache removidos")
    return removed_count

def create_gitkeep_files():
    """Cria arquivos .gitkeep em diretórios importantes"""
    print("📌 Criando arquivos .gitkeep...")
    
    important_dirs = [
        "logs", "temp", "output", "data/samples", 
        "data/models", "data/profiles"
    ]
    
    created_count = 0
    
    for dir_name in important_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            gitkeep_path = dir_path / ".gitkeep"
            if not gitkeep_path.exists():
                gitkeep_path.touch()
                created_count += 1
                print(f"📌 Criado: {gitkeep_path}")
    
    print(f"✅ {created_count} arquivos .gitkeep criados")
    return created_count

def show_disk_usage():
    """Mostra uso de disco por diretório"""
    print("💽 Uso de disco por diretório:")
    
    dirs_to_check = ["output", "temp", "logs", "data", "src", "tests"]
    
    for dir_name in dirs_to_check:
        dir_path = Path(dir_name)
        if dir_path.exists():
            total_size = sum(f.stat().st_size for f in dir_path.rglob("*") if f.is_file())
            size_mb = total_size / 1024 / 1024
            file_count = len([f for f in dir_path.rglob("*") if f.is_file()])
            print(f"📁 {dir_name:10s}: {size_mb:8.1f}MB ({file_count:4d} arquivos)")

def main():
    """Função principal"""
    parser = argparse.ArgumentParser(description="Ferramenta de limpeza do Maestro Pipeline")
    parser.add_argument("--aggressive", action="store_true", 
                        help="Limpeza agressiva (remove até PDFs temporários)")
    parser.add_argument("--logs-days", type=int, default=7,
                        help="Dias para manter logs (padrão: 7)")
    parser.add_argument("--organize", action="store_true",
                        help="Organiza arquivos de output por data")
    parser.add_argument("--disk-usage", action="store_true",
                        help="Mostra apenas uso de disco")
    
    args = parser.parse_args()
    
    print("🧹 Maestro Pipeline - Ferramenta de Limpeza")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if args.disk_usage:
        show_disk_usage()
        return
    
    print(f"\n🚀 Iniciando limpeza {'agressiva' if args.aggressive else 'normal'}...")
    
    total_removed = 0
    
    # Limpezas principais
    total_removed += clean_temp_files(aggressive=args.aggressive)
    total_removed += clean_old_logs(days=args.logs_days)
    total_removed += clean_cache_files()
    total_removed += remove_empty_directories()
    
    # Organização (opcional)
    if args.organize:
        organize_output_files()
    
    # Manutenção
    create_gitkeep_files()
    
    print(f"\n✅ Limpeza concluída!")
    print(f"📊 Total: {total_removed} itens removidos")
    
    # Mostra uso de disco após limpeza
    print("\n💽 Uso de disco após limpeza:")
    show_disk_usage()
    
    # Recomendações
    print("\n💡 Recomendações:")
    
    # Verifica se temp ainda está grande
    temp_size = sum(f.stat().st_size for f in Path("temp").rglob("*") if f.is_file()) / 1024 / 1024
    if temp_size > 50:
        print("⚠️  Pasta temp/ ainda grande - considere --aggressive para limpeza completa")
    
    # Verifica se output está desorganizado
    output_files = len(list(Path("output").glob("*.mxl"))) if Path("output").exists() else 0
    if output_files > 20:
        print("📦 Muitos arquivos em output/ - considere --organize para organizar por data")
    
    print("🎯 Execute novamente com --disk-usage para monitorar espaço em disco")

if __name__ == "__main__":
    main()