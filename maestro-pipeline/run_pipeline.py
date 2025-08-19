#!/usr/bin/env python3
"""
Maestro Pipeline - Script Principal Simplificado
Interface amigável para execução do pipeline PDF → MusicXML
"""
import os
import sys
import argparse
from pathlib import Path

# Adiciona src ao path para imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from pipeline import MaestroPipeline
    from batch_processor import BatchProcessor
except ImportError as e:
    print(f"❌ Erro ao importar módulos: {e}")
    print("💡 Execute primeiro: python setup.py")
    sys.exit(1)

def show_welcome():
    """Mostra mensagem de boas-vindas"""
    print("🎼 Maestro Pipeline - Conversão PDF → MusicXML")
    print("   Sistema inteligente para digitalização de partituras")
    print("   Otimizado para acervo musical brasileiro")
    print()

def validate_environment():
    """Valida ambiente antes de executar"""
    missing_files = []
    
    # Arquivos essenciais
    required_files = [
        ".env",
        "service_account.json", 
        "audiveris-latest.jar"
    ]
    
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Arquivos de configuração faltando:")
        for file in missing_files:
            print(f"   - {file}")
        print("\n💡 Execute primeiro: python setup.py")
        return False
    
    # Testa imports críticos
    try:
        import boto3
        import gspread
        import google.generativeai
    except ImportError as e:
        print(f"❌ Dependências faltando: {e}")
        print("💡 Execute: pip install -r requirements.txt")
        return False
    
    return True

def show_cost_estimate(batch_size):
    """Mostra estimativa de custos"""
    cost_per_file = 0.04  # USD médio por arquivo
    total_cost = batch_size * cost_per_file
    
    print(f"💰 Estimativa de custos:")
    print(f"   - Por arquivo: ~$0.04 USD")
    print(f"   - Lote de {batch_size}: ~${total_cost:.2f} USD")
    print(f"   - APIs: Google Gemini + AWS S3")
    print()

def run_single_file(file_id, test_mode=True):
    """Processa um único arquivo"""
    print(f"📄 Processando arquivo único: {file_id}")
    
    try:
        import asyncio
        
        # Criar instância do pipeline
        pipeline = MaestroPipeline(
            test_flight=test_mode,
            no_s3_upload=True,  # Sempre no-s3-upload para single file
            batch_size=1
        )
        
        # Executar pipeline async
        result = asyncio.run(pipeline.run_pipeline())
        
        if result.get('summary'):
            print(f"✅ Pipeline executado com sucesso!")
            print(f"Resumo: {result['summary']}")
        else:
            print(f"❌ Falha no processamento: {result.get('error', 'Erro desconhecido')}")
            
        return 'error' not in result
        
    except Exception as e:
        print(f"❌ Erro durante processamento: {e}")
        return False

def run_batch_processing(batch_size, start_index=0, test_mode=True, max_retries=2):
    """Processa lote de arquivos"""
    print(f"📦 Processando lote de {batch_size} arquivos")
    print(f"📍 Começando do índice: {start_index}")
    
    if test_mode:
        print("🧪 Modo TESTE - não fará upload para S3")
    else:
        print("⚠️  Modo PRODUÇÃO - fará upload para S3")
        confirm = input("Confirma processamento em produção? (sim/não): ")
        if confirm.lower() not in ['sim', 's', 'yes', 'y']:
            print("❌ Cancelado pelo usuário")
            return False
    
    try:
        batch_processor = BatchProcessor(
            batch_size=batch_size,
            start_index=start_index,
            test_mode=test_mode,
            max_retries=max_retries
        )
        
        results = batch_processor.process_batch()
        
        # Relatório de resultados
        successful = len([r for r in results if r.success])
        failed = len(results) - successful
        
        print(f"\n📊 Resultados do lote:")
        print(f"   ✅ Sucessos: {successful}/{len(results)}")
        print(f"   ❌ Falhas: {failed}/{len(results)}")
        print(f"   📈 Taxa de sucesso: {(successful/len(results)*100):.1f}%")
        
        # Mostra arquivos gerados
        output_dir = Path("output")
        if output_dir.exists():
            xml_count = len(list(output_dir.glob("*.mxl")))
            print(f"   🎵 Total XMLs gerados: {xml_count}")
        
        return successful > 0
        
    except KeyboardInterrupt:
        print("\n⚠️  Processamento interrompido pelo usuário")
        return False
    except Exception as e:
        print(f"❌ Erro durante processamento em lote: {e}")
        return False

def show_next_steps(success, test_mode):
    """Mostra próximos passos após processamento"""
    print("\n" + "="*50)
    
    if success:
        print("🎉 PROCESSAMENTO CONCLUÍDO!")
        print("\n📍 Próximos passos:")
        print("   1. Confira arquivos XML em: output/")
        print("   2. Verifique planilha Google para detalhes")
        print("   3. Teste abrir XMLs no MuseScore")
        
        if test_mode:
            print("   4. Se satisfeito, execute sem --test para produção")
        
        print("\n💡 Comandos úteis:")
        print("   - Ver status: python tools/status_check.py")
        print("   - Limpar temp: python tools/cleanup.py")
        print("   - Ver XMLs: ls output/*.mxl")
        
    else:
        print("⚠️  PROCESSAMENTO COM PROBLEMAS")
        print("\n🔍 Para diagnosticar:")
        print("   1. Verifique logs: tail -50 logs/latest.log")
        print("   2. Execute testes: python tools/status_check.py")
        print("   3. Consulte: docs/TROUBLESHOOTING.md")

def main():
    """Função principal"""
    parser = argparse.ArgumentParser(
        description="Pipeline PDF → MusicXML para partituras brasileiras",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:

  # Teste com 1 arquivo específico
  python run_pipeline.py --single-file "valsa-op-15" --test

  # Teste com lote pequeno (10 arquivos)
  python run_pipeline.py --batch-size 10 --test

  # Processamento de produção (50 arquivos)
  python run_pipeline.py --batch-size 50 --production

  # Continuar de onde parou (a partir do arquivo 100)
  python run_pipeline.py --batch-size 25 --start-index 100 --production

Para mais informações, consulte: README.md e docs/GUIA_USUARIO.md
        """
    )
    
    # Argumentos principais
    parser.add_argument("--single-file", type=str,
                        help="Processar apenas um arquivo específico")
    parser.add_argument("--batch-size", type=int, default=10,
                        help="Número de arquivos por lote (padrão: 10)")
    parser.add_argument("--start-index", type=int, default=0,
                        help="Índice inicial do lote (padrão: 0)")
    
    # Modos de operação
    parser.add_argument("--test", action="store_true", 
                        help="Modo teste (não faz upload para S3)")
    parser.add_argument("--production", action="store_true",
                        help="Modo produção (faz upload para S3)")
    
    # Configurações avançadas
    parser.add_argument("--max-retries", type=int, default=2,
                        help="Máximo de tentativas por arquivo (padrão: 2)")
    parser.add_argument("--no-s3-upload", action="store_true",
                        help="Não fazer upload para S3 (mesmo em produção)")
    parser.add_argument("--min-quality", type=float,
                        help="Score mínimo de qualidade (substitui configuração)")
    parser.add_argument("--timeout", type=int,
                        help="Timeout por arquivo em segundos")
    
    # Parse argumentos
    args = parser.parse_args()
    
    # Mostra boas-vindas
    show_welcome()
    
    # Validação de ambiente
    if not validate_environment():
        sys.exit(1)
    
    # Determina modo de operação
    if args.production and args.test:
        print("❌ Não pode usar --production e --test ao mesmo tempo")
        sys.exit(1)
    
    test_mode = not args.production if not args.test else True
    
    # Estimativa de custos para lotes grandes
    if not test_mode and (args.batch_size > 20 or args.single_file is None):
        batch_size = 1 if args.single_file else args.batch_size
        show_cost_estimate(batch_size)
    
    # Processamento
    success = False
    
    if args.single_file:
        success = run_single_file(
            file_id=args.single_file,
            test_mode=test_mode
        )
    else:
        success = run_batch_processing(
            batch_size=args.batch_size,
            start_index=args.start_index,
            test_mode=test_mode,
            max_retries=args.max_retries
        )
    
    # Próximos passos
    show_next_steps(success, test_mode)
    
    # Exit code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()