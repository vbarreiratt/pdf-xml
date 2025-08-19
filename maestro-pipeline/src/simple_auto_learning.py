#!/usr/bin/env python3
"""
🔄 AUTO-MELHORAMENTO SIMPLIFICADO
=================================
Versão simplificada que funciona com os componentes existentes
"""

import json
import glob
import logging
from datetime import datetime
from pathlib import Path
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append('src')

def count_xml_files(directory="output"):
    """Contar arquivos MusicXML"""
    xml_files = glob.glob(f"{directory}/*.mxl") + glob.glob(f"{directory}/*.xml")
    return xml_files

def extract_features_simple(xml_files, max_files=None):
    """Extrair features usando o extrator existente"""
    try:
        from feature_extractor import FeatureExtractor
        extractor = FeatureExtractor()
        
        features_list = []
        files_to_process = xml_files[:max_files] if max_files else xml_files
        
        print(f"🎵 Processando {len(files_to_process)} arquivos...")
        
        for i, xml_file in enumerate(files_to_process):
            try:
                print(f"   {i+1}/{len(files_to_process)}: {Path(xml_file).name}")
                features = extractor.extract_all_features(xml_file)
                
                if features:
                    features_list.append({
                        'file': Path(xml_file).name,
                        'features': features,
                        'timestamp': datetime.now().isoformat()
                    })
                    print(f"     ✅ {len(features)} features extraídas")
                else:
                    print(f"     ❌ Sem features")
                    
            except Exception as e:
                print(f"     ❌ Erro: {e}")
        
        return features_list
        
    except ImportError as e:
        print(f"❌ Erro de import: {e}")
        return []

def train_models_simple(features_file):
    """Treinar modelos usando o trainer existente"""
    try:
        from ml_model_trainer import MLModelTrainer
        
        print("🧠 Iniciando treinamento de modelos...")
        trainer = MLModelTrainer()
        
        # Treinar modelos
        result = trainer.train_from_features_file(
            features_file,
            output_dir="output/trained_models",
            verbose=True
        )
        
        return result
        
    except ImportError as e:
        print(f"❌ Erro de import ML trainer: {e}")
        return None
    except Exception as e:
        print(f"❌ Erro no treinamento: {e}")
        return None

def run_simple_auto_learning(min_files=5, max_process=None):
    """Executar auto-melhoramento simplificado"""
    print("🚀 AUTO-MELHORAMENTO SIMPLIFICADO")
    print("=" * 50)
    
    # 1. Detectar arquivos
    xml_files = count_xml_files()
    print(f"📊 Arquivos MusicXML encontrados: {len(xml_files)}")
    
    if len(xml_files) < min_files:
        print(f"⏸️ Insuficientes arquivos para treinar ({len(xml_files)} < {min_files})")
        return False
    
    # 2. Extrair features
    print(f"🎵 Extraindo features...")
    features_list = extract_features_simple(xml_files, max_process)
    
    if not features_list:
        print("❌ Nenhuma feature extraída")
        return False
    
    # 3. Salvar features
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path("output/ml_simple")
    output_dir.mkdir(exist_ok=True)
    
    features_file = output_dir / f"features_simple_{timestamp}.json"
    with open(features_file, 'w') as f:
        json.dump(features_list, f, indent=2)
    
    print(f"💾 Features salvas: {features_file}")
    print(f"📊 Total de samples: {len(features_list)}")
    
    # 4. Treinar modelos
    print("🤖 Treinando modelos...")
    training_result = train_models_simple(str(features_file))
    
    if training_result:
        print("🎉 Treinamento concluído com sucesso!")
        return True
    else:
        print("❌ Erro no treinamento")
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-melhoramento simplificado")
    parser.add_argument('--min-files', type=int, default=5, help='Mínimo de arquivos')
    parser.add_argument('--max-process', type=int, help='Máximo de arquivos a processar')
    parser.add_argument('--test', action='store_true', help='Apenas testar (processar 3 arquivos)')
    
    args = parser.parse_args()
    
    if args.test:
        print("🧪 MODO TESTE - Processando apenas 3 arquivos")
        args.max_process = 3
    
    success = run_simple_auto_learning(
        min_files=args.min_files,
        max_process=args.max_process
    )
    
    if success:
        print("\n🎯 AUTO-MELHORAMENTO CONCLUÍDO COM SUCESSO!")
    else:
        print("\n❌ AUTO-MELHORAMENTO FALHOU")
