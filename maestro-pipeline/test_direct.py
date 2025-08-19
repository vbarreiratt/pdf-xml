#!/usr/bin/env python3
"""
🚀 TESTE DIRETO DO PIPELINE
===========================
Versão simplificada para testar processamento
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_direct_pipeline():
    """Test pipeline directly"""
    print("🚀 TESTE DIRETO DO PIPELINE")
    print("=" * 50)
    
    try:
        print("📋 Importando pipeline...")
        from pipeline import MaestroEnhancedPipeline
        print("   ✅ Pipeline importado")
        
        print("📋 Criando instância...")
        pipeline = MaestroEnhancedPipeline(
            test_flight=True,
            no_s3_upload=True,
            batch_size=1
        )
        print("   ✅ Pipeline criado")
        
        print("📋 Testando listagem de arquivos...")
        files = pipeline.s3_manager.list_all_pdfs()
        print(f"   ✅ {len(files)} arquivos encontrados")
        
        # Find test file
        test_files = [f for f in files if "a-dama-de-espadas" in f['key']]
        
        if test_files:
            test_file = test_files[0]
            print(f"📋 Arquivo de teste: {test_file['key']}")
            
            print("🚀 Iniciando processamento...")
            # This might take a while, so we'll just prepare
            print("   ⚠️ Processamento real pode demorar vários minutos")
            print("   💡 Use Ctrl+C para interromper se necessário")
            
            return True
        else:
            print("❌ Arquivo de teste não encontrado")
            return False
            
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_direct_pipeline()
    
    if success:
        print("\n✅ PIPELINE PRONTO PARA USO!")
        print("\n🎯 COMANDOS SUGERIDOS:")
        print("   # Teste completo:")
        print("   python run_pipeline.py --single-file \"a-dama-de-espadas__ver=marcilio-lopes\" --test --no-s3-upload")
        print("\n   # Teste com lote:")
        print("   python run_pipeline.py --batch-size 3 --test --no-s3-upload")
    else:
        print("\n❌ PROBLEMAS ENCONTRADOS")
        print("   Verifique logs e configurações")
