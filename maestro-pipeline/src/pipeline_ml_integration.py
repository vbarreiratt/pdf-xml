#!/usr/bin/env python3
"""
🔄 PIPELINE INTEGRADO COM AUTO-MELHORAMENTO
=============================================
Extensão do pipeline principal para incluir aprendizagem contínua automática

Este módulo adiciona:
1. Hook para trigger automático de ML após processamento
2. Aprendizagem contínua integrada no workflow
3. Auto-melhoramento sem intervenção manual
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from continuous_learning import ContinuousLearningSystem

class PipelineMLIntegration:
    """
    🔗 Integração ML com Pipeline Principal
    
    Adiciona capacidades de aprendizagem contínua ao pipeline,
    permitindo que o sistema aprenda automaticamente conforme
    novos arquivos são processados.
    """
    
    def __init__(self, enable_auto_learning: bool = True, min_files_for_retrain: int = 10):
        self.enable_auto_learning = enable_auto_learning
        self.min_files_for_retrain = min_files_for_retrain
        self.learning_system = ContinuousLearningSystem(min_new_files=min_files_for_retrain)
        
        # Configure logging
        self.logger = logging.getLogger(__name__)
    
    async def post_processing_hook(self, pipeline_results: Dict) -> Dict:
        """
        🪝 Hook executado após processamento do pipeline
        
        Verifica se novos arquivos foram criados e triggera
        aprendizagem contínua se necessário.
        """
        if not self.enable_auto_learning:
            self.logger.info("🔇 Auto-learning disabled")
            return {'auto_learning': False, 'reason': 'disabled'}
        
        self.logger.info("🔍 Checking for auto-learning opportunities...")
        
        try:
            # Check if we have new files to learn from
            status = self.learning_system.get_system_status()
            
            should_learn = (
                status['new_files_detected'] >= self.min_files_for_retrain or
                status['should_retrain']
            )
            
            if should_learn:
                self.logger.info("🧠 Triggering automatic learning cycle...")
                learning_result = await self.learning_system.run_continuous_learning_cycle()
                
                return {
                    'auto_learning': True,
                    'trigger_reason': status['retrain_reason'],
                    'learning_result': learning_result
                }
            else:
                self.logger.info("⏸️ Auto-learning not triggered")
                return {
                    'auto_learning': False,
                    'reason': f"Insufficient new files ({status['new_files_detected']} < {self.min_files_for_retrain})",
                    'status': status
                }
                
        except Exception as e:
            self.logger.error(f"❌ Auto-learning error: {e}")
            return {
                'auto_learning': False,
                'error': str(e)
            }
    
    async def manual_learning_trigger(self) -> Dict:
        """
        🎯 Trigger manual de aprendizagem
        
        Força execução do ciclo de aprendizagem independente
        dos critérios automáticos.
        """
        self.logger.info("🎯 Manual learning trigger activated...")
        
        try:
            result = await self.learning_system.run_continuous_learning_cycle()
            return {
                'success': True,
                'manual_trigger': True,
                'result': result
            }
        except Exception as e:
            self.logger.error(f"❌ Manual learning error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_learning_status(self) -> Dict:
        """Obter status do sistema de aprendizagem"""
        return self.learning_system.get_system_status()


# Patch para o pipeline principal
class EnhancedPipelineWithML:
    """
    🚀 Pipeline Enhanced com ML Integrado
    
    Versão estendida do pipeline que inclui aprendizagem
    contínua automática.
    """
    
    def __init__(self, original_pipeline, enable_ml: bool = True):
        self.original_pipeline = original_pipeline
        self.ml_integration = PipelineMLIntegration(enable_auto_learning=enable_ml)
        
        # Configure logging
        self.logger = logging.getLogger(__name__)
    
    async def run_enhanced(self, *args, **kwargs) -> Dict:
        """
        Executar pipeline com ML integrado
        
        1. Executa pipeline original
        2. Triggera aprendizagem contínua
        3. Retorna resultados combinados
        """
        self.logger.info("🚀 Starting Enhanced Pipeline with ML Integration...")
        
        # Execute original pipeline
        pipeline_results = await self.original_pipeline.run_enhanced(*args, **kwargs)
        
        # Trigger ML learning if enabled
        ml_results = await self.ml_integration.post_processing_hook(pipeline_results)
        
        # Combine results
        enhanced_results = {
            'pipeline_results': pipeline_results,
            'ml_integration': ml_results,
            'timestamp': datetime.now().isoformat(),
            'pipeline_version': 'V3_with_ML'
        }
        
        # Log summary
        self._log_enhanced_summary(enhanced_results)
        
        return enhanced_results
    
    def _log_enhanced_summary(self, results: Dict):
        """Log resumo dos resultados"""
        pipeline_summary = results['pipeline_results'].get('summary', {})
        ml_summary = results['ml_integration']
        
        self.logger.info("📊 ENHANCED PIPELINE SUMMARY")
        self.logger.info("=" * 50)
        
        # Pipeline results
        if 'total_processed' in pipeline_summary:
            self.logger.info(f"Files Processed: {pipeline_summary['total_processed']}")
        
        if 'success_rate' in pipeline_summary:
            self.logger.info(f"Success Rate: {pipeline_summary['success_rate']:.1%}")
        
        # ML results
        if ml_summary.get('auto_learning', False):
            learning_result = ml_summary.get('learning_result', {})
            self.logger.info(f"🧠 ML Auto-Learning: ACTIVATED")
            self.logger.info(f"   New Files: {learning_result.get('new_files', 0)}")
            self.logger.info(f"   Features Extracted: {learning_result.get('features_extracted', 0)}")
            self.logger.info(f"   Models Retrained: {learning_result.get('models_retrained', False)}")
        else:
            self.logger.info(f"🧠 ML Auto-Learning: {ml_summary.get('reason', 'SKIPPED')}")


# Exemplo de uso
async def example_integrated_pipeline():
    """
    Exemplo de como usar o pipeline integrado com ML
    """
    # Importar pipeline original (assumindo que existe)
    # from pipeline import MaestroPipelineEnhanced
    
    # original_pipeline = MaestroPipelineEnhanced()
    # enhanced_pipeline = EnhancedPipelineWithML(original_pipeline, enable_ml=True)
    
    # Executar pipeline com ML integrado
    # results = await enhanced_pipeline.run_enhanced(
    #     test_flight=True,
    #     batch_size=50,
    #     export_metadata=True
    # )
    
    # Resultados incluem tanto pipeline quanto ML
    # pipeline_data = results['pipeline_results']
    # ml_data = results['ml_integration']
    
    pass


if __name__ == "__main__":
    print("""
🔄 PIPELINE INTEGRADO COM AUTO-MELHORAMENTO
==========================================

Este módulo permite integrar aprendizagem contínua ao pipeline principal.

MODOS DE OPERAÇÃO:

1. AUTOMÁTICO (Recomendado):
   - Pipeline executa normalmente
   - Após processamento, verifica se há novos arquivos
   - Se threshold atingido, retreina automaticamente
   - Zero intervenção manual

2. MANUAL:
   - Pipeline executa sem ML
   - Usuario decide quando treinar
   - Controle total sobre quando retreinar

3. HÍBRIDO:
   - Pipeline com ML automático
   - + triggers manuais quando necessário

CONFIGURAÇÃO:
- min_files_for_retrain: Mínimo de arquivos para auto-retreinar
- enable_auto_learning: Liga/desliga aprendizagem automática

EXEMPLO DE USO:
```python
# Pipeline com ML automático
enhanced_pipeline = EnhancedPipelineWithML(original_pipeline, enable_ml=True)
results = await enhanced_pipeline.run_enhanced(test_flight=True, batch_size=50)

# Trigger manual
ml_result = await enhanced_pipeline.ml_integration.manual_learning_trigger()
```
""")
