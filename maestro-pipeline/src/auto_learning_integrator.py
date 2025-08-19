#!/usr/bin/env python3
"""
🔄 INTEGRADOR DE AUTO-MELHORAMENTO
=================================
Integra o sistema de auto-melhoramento no pipeline principal
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

class AutoLearningIntegrator:
    """Integrador para habilitar auto-melhoramento no pipeline"""
    
    def __init__(self):
        self.src_path = Path(__file__).parent
        sys.path.append(str(self.src_path))
        
        self.config_file = "config/auto_learning_config.json"
        self.ensure_config_exists()
    
    def ensure_config_exists(self):
        """Garantir que existe configuração de auto-melhoramento"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        if not Path(self.config_file).exists():
            default_config = {
                "auto_learning_enabled": True,
                "min_files_for_retraining": 50,
                "auto_retrain_threshold": 60,
                "neural_networks_enabled": True,
                "continuous_learning_mode": "hybrid",
                "last_training_timestamp": None,
                "training_frequency_hours": 24,
                "feature_extraction_method": "comprehensive",
                "ml_models_enabled": ["random_forest", "gradient_boosting", "neural_network"],
                "performance_monitoring": True
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(default_config, f, indent=2)
    
    def get_auto_learning_status(self) -> Dict[str, Any]:
        """Obter status atual do auto-melhoramento"""
        with open(self.config_file, 'r') as f:
            config = json.load(f)
        
        # Verificar arquivos disponíveis
        from full_auto_learning import FullAutoLearningSystem
        system = FullAutoLearningSystem()
        xml_files = system.discover_musicxml_files()
        
        # Verificar modelos treinados
        models_dir = Path("output/trained_models_v2")
        models_exist = models_dir.exists() and len(list(models_dir.glob("*.pkl"))) > 0
        
        status = {
            "auto_learning_enabled": config["auto_learning_enabled"],
            "dataset_size": len(xml_files),
            "dataset_ready": len(xml_files) >= config["min_files_for_retraining"],
            "neural_networks_viable": len(xml_files) >= 50,
            "models_trained": models_exist,
            "continuous_learning_mode": config["continuous_learning_mode"],
            "last_training": config.get("last_training_timestamp"),
            "config": config
        }
        
        return status
    
    def should_trigger_auto_learning(self) -> bool:
        """Verificar se deve disparar auto-melhoramento"""
        status = self.get_auto_learning_status()
        
        if not status["auto_learning_enabled"]:
            return False
        
        if not status["dataset_ready"]:
            return False
        
        # Se nunca treinou, disparar
        if not status["last_training"]:
            return True
        
        # Se tem muito mais arquivos que a última vez, retreinar
        # (lógica a ser implementada baseada em threshold)
        
        return False
    
    def integrate_with_pipeline(self) -> str:
        """Integrar auto-melhoramento com pipeline principal"""
        print("🔄 INTEGRANDO AUTO-MELHORAMENTO NO PIPELINE")
        print("=" * 50)
        
        # Ler pipeline principal
        pipeline_file = "src/pipeline.py"
        
        if not Path(pipeline_file).exists():
            return "❌ Pipeline principal não encontrado"
        
        # Criar código de integração
        integration_code = '''
# ===== AUTO-MELHORAMENTO INTEGRATION =====
def check_auto_learning_trigger(self):
    """Verificar se deve disparar auto-melhoramento"""
    try:
        from auto_learning_integrator import AutoLearningIntegrator
        integrator = AutoLearningIntegrator()
        return integrator.should_trigger_auto_learning()
    except Exception as e:
        logger.warning(f"Auto-learning check failed: {e}")
        return False

def trigger_auto_learning(self):
    """Disparar ciclo de auto-melhoramento"""
    try:
        from full_auto_learning import FullAutoLearningSystem
        logger.info("🤖 Iniciando auto-melhoramento...")
        
        system = FullAutoLearningSystem()
        result = system.run_full_cycle()
        
        if result.get('auto_learning_cycle', {}).get('success'):
            logger.info("✅ Auto-melhoramento concluído com sucesso!")
            return True
        else:
            logger.error("❌ Falha no auto-melhoramento")
            return False
            
    except Exception as e:
        logger.error(f"Auto-learning execution failed: {e}")
        return False

def post_processing_auto_learning_hook(self):
    """Hook pós-processamento para auto-melhoramento"""
    if self.check_auto_learning_trigger():
        logger.info("🎯 Disparando auto-melhoramento...")
        self.trigger_auto_learning()
# ===== END AUTO-MELHORAMENTO INTEGRATION =====
'''
        
        # Salvar código de integração
        integration_file = "src/pipeline_auto_learning_integration.py"
        
        with open(integration_file, 'w') as f:
            f.write(f'''#!/usr/bin/env python3
"""
Pipeline Auto-Learning Integration
Generated on {datetime.now().isoformat()}
"""

{integration_code}
''')
        
        print(f"✅ Código de integração criado: {integration_file}")
        
        # Criar instruções de integração
        instructions = f"""
🔄 INSTRUÇÕES DE INTEGRAÇÃO

1. **Adicionar import no pipeline.py:**
   ```python
   from pipeline_auto_learning_integration import *
   ```

2. **Adicionar métodos à classe MusicXMLProcessor:**
   - check_auto_learning_trigger()
   - trigger_auto_learning()
   - post_processing_auto_learning_hook()

3. **Adicionar hook no final do processamento:**
   ```python
   # No final do método process_file() ou similar:
   self.post_processing_auto_learning_hook()
   ```

4. **Configurar auto-melhoramento:**
   - Arquivo de config: {self.config_file}
   - Editar min_files_for_retraining, etc.

5. **Testar integração:**
   ```bash
   python src/pipeline.py --test-flight
   ```
"""
        
        with open("INTEGRATION_INSTRUCTIONS.md", 'w') as f:
            f.write(instructions)
        
        print("📋 Instruções salvas: INTEGRATION_INSTRUCTIONS.md")
        
        return "✅ Integração preparada com sucesso!"
    
    def create_monitoring_dashboard(self) -> str:
        """Criar dashboard de monitoramento"""
        status = self.get_auto_learning_status()
        
        dashboard = f"""
🎯 AUTO-MELHORAMENTO DASHBOARD
============================

📊 STATUS ATUAL:
• Auto-learning: {'✅ HABILITADO' if status['auto_learning_enabled'] else '❌ DESABILITADO'}
• Dataset: {status['dataset_size']} arquivos {'✅' if status['dataset_ready'] else '⚠️'}
• Neural Networks: {'✅ VIÁVEL' if status['neural_networks_viable'] else '⚠️ LIMITADO'}
• Modelos Treinados: {'✅ SIM' if status['models_trained'] else '❌ NÃO'}
• Modo: {status['continuous_learning_mode'].upper()}

🤖 CAPACIDADES ML:
• Random Forest: ✅ Disponível
• Gradient Boosting: ✅ Disponível  
• Neural Networks: {'✅ Habilitadas' if status['neural_networks_viable'] else '⚠️ Dataset insuficiente'}

📈 PRÓXIMOS PASSOS:
• {'✅ Dataset pronto para treinamento avançado' if status['dataset_ready'] else '⚠️ Coletar mais arquivos'}
• {'✅ Neural Networks viáveis' if status['neural_networks_viable'] else '📊 Expandir dataset para >50 arquivos'}
• {'🔄 Treinar modelos ML' if not status['models_trained'] else '✅ Modelos disponíveis'}

⚙️ CONFIGURAÇÃO:
• Arquivo: {self.config_file}
• Última atualização: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        dashboard_file = "AUTO_LEARNING_DASHBOARD.md"
        with open(dashboard_file, 'w') as f:
            f.write(dashboard)
        
        print(dashboard)
        print(f"\n💾 Dashboard salvo: {dashboard_file}")
        
        return dashboard_file

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Integrador de Auto-melhoramento")
    parser.add_argument('--status', action='store_true', help='Mostrar status atual')
    parser.add_argument('--integrate', action='store_true', help='Integrar com pipeline')
    parser.add_argument('--dashboard', action='store_true', help='Criar dashboard')
    parser.add_argument('--full-setup', action='store_true', help='Setup completo')
    
    args = parser.parse_args()
    
    integrator = AutoLearningIntegrator()
    
    if args.status:
        status = integrator.get_auto_learning_status()
        print("📊 STATUS DO AUTO-MELHORAMENTO:")
        print(json.dumps(status, indent=2, ensure_ascii=False))
        
    elif args.integrate:
        result = integrator.integrate_with_pipeline()
        print(result)
        
    elif args.dashboard:
        integrator.create_monitoring_dashboard()
        
    elif args.full_setup:
        print("🚀 SETUP COMPLETO DE AUTO-MELHORAMENTO")
        print("=" * 40)
        
        # 1. Status
        print("\n1️⃣ VERIFICANDO STATUS...")
        status = integrator.get_auto_learning_status()
        print(f"   Dataset: {status['dataset_size']} arquivos")
        print(f"   Neural Networks: {'✅' if status['neural_networks_viable'] else '⚠️'}")
        
        # 2. Integração
        print("\n2️⃣ PREPARANDO INTEGRAÇÃO...")
        result = integrator.integrate_with_pipeline()
        print(f"   {result}")
        
        # 3. Dashboard
        print("\n3️⃣ CRIANDO DASHBOARD...")
        integrator.create_monitoring_dashboard()
        
        print("\n🎯 SETUP COMPLETO FINALIZADO!")
        print("📋 Próximo passo: Seguir instruções em INTEGRATION_INSTRUCTIONS.md")
        
    else:
        print("🔄 Auto-learning Integrator")
        print("Use --help para ver opções disponíveis")

if __name__ == "__main__":
    main()
