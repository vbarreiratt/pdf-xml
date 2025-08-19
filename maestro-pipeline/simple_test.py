#!/usr/bin/env python3
"""
🎯 COMANDO SIMPLES PARA TESTE
============================
Versão simplificada para testar uma partitura específica
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def test_single_file(file_name: str):
    """Test processing a single file"""
    print(f"🎯 PROCESSANDO: {file_name}")
    print("=" * 50)
    
    try:
        # Import components
        from src.pipeline import MaestroEnhancedPipeline
        
        print("📋 Criando pipeline...")
        pipeline = MaestroEnhancedPipeline(
            test_flight=True,
            no_s3_upload=True,
            batch_size=1
        )
        
        print("📡 Buscando arquivo no S3...")
        all_files = await pipeline._get_pdf_list()
        
        # Find matching file
        matching_files = [f for f in all_files if file_name in f['key']]
        
        if not matching_files:
            print(f"❌ Arquivo não encontrado: {file_name}")
            print("📋 Arquivos disponíveis (primeiros 10):")
            for i, f in enumerate(all_files[:10]):
                name = f['key'].split('/')[-1].replace('.pdf', '')
                print(f"   {i+1}. {name}")
            return False
        
        file_info = matching_files[0]
        print(f"✅ Arquivo encontrado: {file_info['key']}")
        print(f"   📏 Tamanho: {file_info.get('size', 0) / 1024 / 1024:.1f} MB")
        
        print("\n🚀 INICIANDO PROCESSAMENTO...")
        print("   ⏱️ Isso pode demorar alguns minutos...")
        
        # Process the file
        result = await pipeline._process_single_pdf_enhanced(file_info)
        
        print(f"\n📊 RESULTADO:")
        print(f"   Status: {result.get('status', 'unknown')}")
        print(f"   Qualidade: {result.get('quality_score', 0):.2f}")
        
        if 'metadata' in result:
            metadata = result['metadata']
            print(f"   Título: {metadata.get('title', 'N/A')}")
            print(f"   Compositor: {metadata.get('composer', 'N/A')}")
        
        if result.get('status') == 'success':
            print(f"\n✅ PROCESSAMENTO CONCLUÍDO!")
            print(f"   Verifique a pasta output/ para os arquivos gerados")
        else:
            print(f"\n⚠️ Processamento teve problemas")
            if 'errors' in result:
                for error in result['errors']:
                    print(f"   - {error}")
        
        return True
        
    except Exception as e:
        print(f"❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("📋 Uso: python simple_test.py <nome-do-arquivo>")
        print("📋 Exemplo: python simple_test.py 'a-dama-de-espadas'")
        return
    
    file_name = sys.argv[1]
    
    # Run async function
    success = asyncio.run(test_single_file(file_name))
    
    if success:
        print(f"\n🎵 ARQUIVO PROCESSADO COM SUCESSO!")
    else:
        print(f"\n⚠️ HOUVE PROBLEMAS NO PROCESSAMENTO")

if __name__ == "__main__":
    main()
