#!/usr/bin/env python3
"""
🧪 TESTE RÁPIDO DE CONFIGURAÇÃO
==============================
Verifica se todas as configurações estão funcionando
"""

def test_config():
    """Test configuration loading"""
    print("🧪 TESTANDO CONFIGURAÇÃO")
    print("=" * 40)
    
    try:
        print("📋 Importando config...")
        import config
        print(f"   ✅ config importado")
        
        print("📋 Verificando atributos...")
        required_attrs = [
            'GEMINI_API_KEY', 'GEMINI_MODEL', 'S3_BUCKET', 
            'OUTPUT_DIR', 'LOGS_DIR', 'TEMP_DIR'
        ]
        
        for attr in required_attrs:
            if hasattr(config.config, attr):
                value = getattr(config.config, attr)
                print(f"   ✅ {attr}: {value}")
            else:
                print(f"   ❌ {attr}: MISSING")
        
        print("\n📋 Testando imports dos módulos...")
        
        from src.s3_manager import S3Manager
        print("   ✅ S3Manager")
        
        from src.consolidated_sheets_logger import ConsolidatedSheetsLogger
        print("   ✅ ConsolidatedSheetsLogger")
        
        from src.gemini_analyzer import GeminiAnalyzer
        print("   ✅ GeminiAnalyzer")
        
        print("\n✅ CONFIGURAÇÃO OK!")
        return True
        
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_simple_s3():
    """Test S3 connection"""
    print("\n🔍 TESTANDO CONEXÃO S3")
    print("=" * 40)
    
    try:
        from src.s3_manager import S3Manager
        s3 = S3Manager()
        
        print("📡 Listando arquivos...")
        files = s3.list_all_pdfs()
        print(f"   ✅ Encontrados {len(files)} arquivos")
        
        if files:
            print("📋 Primeiros 5 arquivos:")
            for i, f in enumerate(files[:5]):
                name = f['key'].split('/')[-1].replace('.pdf', '')
                print(f"   {i+1}. {name}")
        
        return True
        
    except Exception as e:
        print(f"❌ ERRO S3: {e}")
        return False

if __name__ == "__main__":
    print("🧪 TESTE COMPLETO DO SISTEMA")
    print("=" * 50)
    
    config_ok = test_config()
    s3_ok = test_simple_s3() if config_ok else False
    
    print(f"\n📊 RESULTADO:")
    print(f"   Configuração: {'✅' if config_ok else '❌'}")
    print(f"   Conexão S3: {'✅' if s3_ok else '❌'}")
    
    if config_ok and s3_ok:
        print(f"\n🚀 SISTEMA PRONTO!")
        print(f"   Comandos sugeridos:")
        print(f"   python run_pipeline.py --single-file \"a-dama-de-espadas__ver=marcilio-lopes\" --test --no-s3-upload")
    else:
        print(f"\n⚠️ RESOLVA OS PROBLEMAS ANTES DE CONTINUAR")
