#!/usr/bin/env python3
"""
🔄 AUTO-MELHORAMENTO ULTRA-SIMPLES
==================================
Versão que funciona em etapas separadas
"""

import json
import glob
import logging
from datetime import datetime
from pathlib import Path
import sys
import os

def step1_count_files():
    """Etapa 1: Contar arquivos"""
    print("📊 ETAPA 1: Contando arquivos MusicXML")
    xml_files = glob.glob("output/*.mxl") + glob.glob("output/*.xml")
    print(f"   Encontrados: {len(xml_files)} arquivos")
    
    # Salvar lista de arquivos
    with open("temp_file_list.json", "w") as f:
        json.dump(xml_files, f, indent=2)
    
    return len(xml_files)

def step2_test_imports():
    """Etapa 2: Testar imports"""
    print("🔧 ETAPA 2: Testando imports necessários")
    
    try:
        sys.path.append('src')
        from feature_extractor import FeatureExtractor
        print("   ✅ FeatureExtractor importado")
        return True
    except Exception as e:
        print(f"   ❌ Erro no import: {e}")
        return False

def step3_extract_one_sample():
    """Etapa 3: Extrair features de um arquivo apenas"""
    print("🎵 ETAPA 3: Testando extração em 1 arquivo")
    
    try:
        # Carregar lista de arquivos
        with open("temp_file_list.json", "r") as f:
            xml_files = json.load(f)
        
        if not xml_files:
            print("   ❌ Nenhum arquivo para processar")
            return False
        
        sys.path.append('src')
        from feature_extractor import FeatureExtractor
        
        extractor = FeatureExtractor()
        test_file = xml_files[0]
        
        print(f"   Processando: {Path(test_file).name}")
        features = extractor.extract_all_features(test_file)
        
        if features:
            print(f"   ✅ Extraídas {len(features)} features")
            
            # Salvar sample
            sample_data = {
                'file': Path(test_file).name,
                'features': features,
                'timestamp': datetime.now().isoformat()
            }
            
            with open("temp_sample_features.json", "w") as f:
                json.dump(sample_data, f, indent=2)
            
            return True
        else:
            print("   ❌ Nenhuma feature extraída")
            return False
            
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False

def step4_show_results():
    """Etapa 4: Mostrar resultados"""
    print("📋 ETAPA 4: Resultados")
    
    try:
        with open("temp_sample_features.json", "r") as f:
            sample = json.load(f)
        
        print(f"   Arquivo: {sample['file']}")
        print(f"   Features: {len(sample['features'])}")
        print(f"   Timestamp: {sample['timestamp']}")
        
        # Mostrar algumas features
        print("   Exemplos de features:")
        for key, value in list(sample['features'].items())[:5]:
            print(f"     {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False

def run_step_by_step():
    """Executar passo a passo"""
    print("🚀 AUTO-MELHORAMENTO ULTRA-SIMPLES")
    print("=" * 50)
    
    # Etapa 1
    file_count = step1_count_files()
    if file_count == 0:
        print("❌ Nenhum arquivo encontrado")
        return False
    
    # Etapa 2
    if not step2_test_imports():
        print("❌ Falha nos imports")
        return False
    
    # Etapa 3
    if not step3_extract_one_sample():
        print("❌ Falha na extração")
        return False
    
    # Etapa 4
    if not step4_show_results():
        print("❌ Falha nos resultados")
        return False
    
    print("\n🎯 TESTE BÁSICO CONCLUÍDO COM SUCESSO!")
    print("✅ Sistema está funcionando corretamente")
    return True

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-melhoramento ultra-simples")
    parser.add_argument('--step', type=int, help='Executar apenas uma etapa (1-4)')
    
    args = parser.parse_args()
    
    if args.step:
        if args.step == 1:
            step1_count_files()
        elif args.step == 2:
            step2_test_imports()
        elif args.step == 3:
            step3_extract_one_sample()
        elif args.step == 4:
            step4_show_results()
        else:
            print("❌ Etapa inválida (use 1-4)")
    else:
        run_step_by_step()
