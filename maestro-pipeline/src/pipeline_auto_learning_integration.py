#!/usr/bin/env python3
"""
Pipeline Auto-Learning Integration
Generated on 2025-08-19T14:37:40.715136
"""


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

