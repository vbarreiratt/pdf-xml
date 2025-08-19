#!/usr/bin/env python3
"""
Batch Processing Tool - Processamento em lotes otimizado
"""
import os
import sys
import argparse
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

def estimate_processing_time(batch_size, avg_time_per_file=150):
    """Estima tempo de processamento"""
    total_seconds = batch_size * avg_time_per_file
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    return f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"

def check_system_ready():
    """Verifica se sistema está pronto"""
    print("🔍 Verificando pré-requisitos...")
    
    # Verifica arquivos essenciais
    required_files = [".env", "service_account.json", "audiveris-latest.jar"]
    missing_files = [f for f in required_files if not Path(f).exists()]
    
    if missing_files:
        print(f"❌ Arquivos faltando: {', '.join(missing_files)}")
        return False
    
    # Testa conectividade básica
    try:
        result = subprocess.run(["python3", "tests/test_s3.py"], 
                              capture_output=True, timeout=30)
        if result.returncode != 0:
            print("❌ Teste S3 falhou")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ Não foi possível testar S3")
        return False
    
    print("✅ Sistema pronto")
    return True

def run_batch(batch_size, start_index=0, production=False, max_retries=2):
    """Executa um lote de processamento"""
    
    # Monta comando
    cmd = [
        "python3", "run_pipeline.py", 
        "--batch-size", str(batch_size),
        "--start-index", str(start_index),
        "--max-retries", str(max_retries)
    ]
    
    if not production:
        cmd.append("--test")
        cmd.append("--no-s3-upload")
    else:
        cmd.append("--production")
    
    print(f"🚀 Executando: {' '.join(cmd)}")
    
    # Executa com log em tempo real
    start_time = datetime.now()
    
    try:
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        # Monitora saída em tempo real
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(f"📊 {output.strip()}")
        
        return_code = process.poll()
        end_time = datetime.now()
        
        duration = end_time - start_time
        
        if return_code == 0:
            print(f"✅ Lote concluído com sucesso em {duration}")
            return True
        else:
            print(f"❌ Lote falhou com código {return_code}")
            return False
            
    except KeyboardInterrupt:
        print("\n⚠️  Processamento interrompido pelo usuário")
        process.terminate()
        return False
    except Exception as e:
        print(f"❌ Erro durante processamento: {e}")
        return False

def run_multiple_batches(total_files, batch_size, start_index=0, 
                        production=False, delay_between_batches=300):
    """Executa múltiplos lotes sequencialmente"""
    
    print(f"🎯 Processando {total_files} arquivos em lotes de {batch_size}")
    print(f"📅 Tempo estimado: {estimate_processing_time(total_files)}")
    print(f"⏱️  Delay entre lotes: {delay_between_batches}s")
    
    if not production:
        print("🧪 Modo TESTE - não fará upload para S3")
    else:
        print("⚠️  Modo PRODUÇÃO - fará upload para S3")
        confirm = input("Confirma processamento em produção? (sim/não): ")
        if confirm.lower() not in ['sim', 's', 'yes', 'y']:
            print("❌ Cancelado pelo usuário")
            return False
    
    batches_completed = 0
    batches_failed = 0
    total_batches = (total_files + batch_size - 1) // batch_size
    
    print(f"\n🚀 Iniciando {total_batches} lotes...")
    
    for batch_num in range(total_batches):
        current_start = start_index + (batch_num * batch_size)
        current_batch_size = min(batch_size, total_files - (batch_num * batch_size))
        
        print(f"\n" + "="*60)
        print(f"📦 LOTE {batch_num + 1}/{total_batches}")
        print(f"📍 Arquivos {current_start} a {current_start + current_batch_size - 1}")
        print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        success = run_batch(
            batch_size=current_batch_size,
            start_index=current_start,
            production=production
        )
        
        if success:
            batches_completed += 1
            print(f"✅ Lote {batch_num + 1} concluído")
        else:
            batches_failed += 1
            print(f"❌ Lote {batch_num + 1} falhou")
            
            # Para em caso de falha?
            if batches_failed >= 2:  # Máximo 2 lotes consecutivos falhando
                print("⚠️  Muitos lotes falhando - parando processamento")
                break
        
        # Delay entre lotes (exceto no último)
        if batch_num < total_batches - 1:
            print(f"⏳ Aguardando {delay_between_batches}s antes do próximo lote...")
            time.sleep(delay_between_batches)
    
    # Relatório final
    print(f"\n" + "="*60)
    print("📊 RELATÓRIO FINAL")
    print("="*60)
    print(f"✅ Lotes completados: {batches_completed}/{total_batches}")
    print(f"❌ Lotes falhados: {batches_failed}/{total_batches}")
    print(f"📈 Taxa de sucesso: {(batches_completed/total_batches)*100:.1f}%")
    
    # Verificar resultados
    output_files = len(list(Path("output").glob("*.mxl"))) if Path("output").exists() else 0
    print(f"🎵 Arquivos XML gerados: {output_files}")
    
    return batches_completed == total_batches

def schedule_overnight_processing(total_files, batch_size, start_time="22:00"):
    """Agenda processamento para execução noturna"""
    print(f"🌙 Agendando processamento noturno para {start_time}")
    
    # Calcula quando começar
    now = datetime.now()
    today_start = datetime.strptime(f"{now.date()} {start_time}", "%Y-%m-%d %H:%M")
    
    if today_start < now:
        # Se já passou da hora hoje, agenda para amanhã
        start_datetime = today_start + timedelta(days=1)
    else:
        start_datetime = today_start
    
    time_to_wait = (start_datetime - now).total_seconds()
    
    print(f"⏰ Processamento começará em {start_datetime}")
    print(f"⏳ Aguardando {time_to_wait/3600:.1f} horas...")
    
    try:
        time.sleep(time_to_wait)
        print(f"🚀 Iniciando processamento programado...")
        return run_multiple_batches(
            total_files=total_files,
            batch_size=batch_size,
            production=True,  # Processamento noturno é sempre produção
            delay_between_batches=60  # Menor delay para processamento noturno
        )
    except KeyboardInterrupt:
        print("⚠️  Agendamento cancelado pelo usuário")
        return False

def show_processing_status():
    """Mostra status atual do processamento"""
    print("📊 STATUS ATUAL DO PROCESSAMENTO")
    print("="*50)
    
    # Verifica arquivos de output
    output_dir = Path("output")
    if output_dir.exists():
        xml_files = list(output_dir.glob("*.mxl"))
        print(f"🎵 XMLs gerados: {len(xml_files)}")
        
        if xml_files:
            latest_xml = max(xml_files, key=lambda f: f.stat().st_mtime)
            xml_age = datetime.now().timestamp() - latest_xml.stat().st_mtime
            print(f"🕐 Último XML: há {xml_age/3600:.1f} horas")
    
    # Verifica logs
    logs_dir = Path("logs")
    if logs_dir.exists():
        log_files = list(logs_dir.glob("*.log"))
        if log_files:
            latest_log = max(log_files, key=lambda f: f.stat().st_mtime)
            print(f"📄 Log ativo: {latest_log.name}")
            
            # Verifica se há processamento ativo
            try:
                with open(latest_log, 'r') as f:
                    lines = f.readlines()[-10:]  # Últimas 10 linhas
                    for line in lines:
                        if "Processing batch" in line or "Converting" in line:
                            print("🔄 Processamento ATIVO detectado")
                            break
                    else:
                        print("⏸️  Nenhum processamento ativo detectado")
            except:
                pass

def main():
    """Função principal"""
    parser = argparse.ArgumentParser(description="Processamento em lotes do Maestro Pipeline")
    
    # Argumentos principais
    parser.add_argument("--size", type=int, default=20,
                        help="Tamanho do lote (padrão: 20)")
    parser.add_argument("--total", type=int, required=False,
                        help="Total de arquivos para processar")
    parser.add_argument("--start", type=int, default=0,
                        help="Índice inicial (padrão: 0)")
    parser.add_argument("--production", action="store_true",
                        help="Modo produção (faz upload para S3)")
    
    # Argumentos avançados
    parser.add_argument("--delay", type=int, default=300,
                        help="Delay entre lotes em segundos (padrão: 300)")
    parser.add_argument("--overnight", type=str, 
                        help="Agenda para execução noturna (formato: HH:MM)")
    parser.add_argument("--status", action="store_true",
                        help="Mostra apenas status atual")
    
    args = parser.parse_args()
    
    print("🔄 Maestro Pipeline - Processamento em Lotes")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if args.status:
        show_processing_status()
        return
    
    # Verifica se sistema está pronto
    if not check_system_ready():
        print("❌ Sistema não está pronto - execute primeiro: python tools/status_check.py")
        return
    
    # Processamento overnight
    if args.overnight:
        if not args.total:
            print("❌ Para processamento overnight, especifique --total")
            return
        
        schedule_overnight_processing(
            total_files=args.total,
            batch_size=args.size,
            start_time=args.overnight
        )
        return
    
    # Processamento imediato
    if args.total:
        # Múltiplos lotes
        success = run_multiple_batches(
            total_files=args.total,
            batch_size=args.size,
            start_index=args.start,
            production=args.production,
            delay_between_batches=args.delay
        )
        
        if success:
            print("🎉 Todos os lotes completados com sucesso!")
        else:
            print("⚠️  Alguns lotes falharam - verifique logs")
    else:
        # Lote único
        success = run_batch(
            batch_size=args.size,
            start_index=args.start,
            production=args.production
        )
        
        if success:
            print("🎉 Lote completado com sucesso!")
        else:
            print("⚠️  Lote falhou - verifique logs")

if __name__ == "__main__":
    main()