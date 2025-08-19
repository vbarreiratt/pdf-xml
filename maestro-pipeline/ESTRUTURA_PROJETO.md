# 📁 Estrutura Organizada do Projeto

## 🎯 Arquivos Principais (Raiz)

```
maestro-pipeline/
├── README.md              # 📖 Guia principal do projeto
├── GUIA_USUARIO.md        # 👤 Tutorial detalhado para usuários
├── run_pipeline.py        # 🚀 Script principal para executar o pipeline
├── setup.py              # ⚙️ Instalação automática
├── requirements.txt      # 📦 Dependências Python
├── service_account.json  # 🔑 Credenciais Google (não versionado)
└── audiveris-latest.jar  # 🎼 Executável Audiveris
```

## 📂 Diretórios Organizados

### `/src/` - Código Principal
```
src/
├── pipeline.py                    # 🎼 Orquestração principal
├── s3_manager.py                  # ☁️ Operações AWS S3
├── gemini_analyzer.py             # 🧠 Extração metadados (IA)
├── audiveris_wrapper.py           # 🎵 Conversão PDF→MusicXML
├── musicxml_validator.py          # ✅ Validação qualidade
├── consolidated_sheets_logger.py  # 📊 Logging Google Sheets
├── metadata_storage.py            # 💾 Armazenamento metadados
├── batch_processor.py             # ⚡ Processamento em lotes
├── ml/                           # 🤖 Machine Learning
│   ├── README.md
│   ├── direct_s3_ml_trainer.py
│   ├── extract_features_50.py
│   ├── ml_quick_start.py
│   └── [outros 4 scripts ML]
└── utils/                        # 🛠️ Utilitários
    └── config.py                 # ⚙️ Configurações
```

### `/tests/` - Testes e Validação
```
tests/
├── quick_test.py                  # ⚡ Teste rápido
├── test_complete_integration.py   # 🔄 Teste integração completa
├── test_s3.py                    # ☁️ Teste AWS S3
├── test_gemini.py                # 🧠 Teste Gemini
├── test_audiveris.py             # 🎵 Teste Audiveris
├── test_sheets.py                # 📊 Teste Google Sheets
└── [outros 8 testes específicos]
```

### `/tools/` - Scripts Utilitários
```
tools/
├── status_check.py    # 📋 Verificação saúde do sistema
├── cleanup.py         # 🧹 Limpeza automática
└── batch_process.py   # ⚡ Processamento lotes avançado
```

### `/docs/` - Documentação
```
docs/
├── ARQUITETURA.md      # 🏗️ Como funciona internamente
├── TROUBLESHOOTING.md  # 🚨 Soluções problemas comuns
├── EXEMPLOS.md         # 💡 Casos de uso práticos
└── reports/           # 📊 Relatórios desenvolvimento
    ├── README.md
    ├── RELATORIO_AUDITORIA_FINAL.md
    ├── MISSAO_6_RELATORIO_FINAL.md
    └── [outros 3 relatórios]
```

### `/output/` - Resultados
```
output/
├── samples/                      # 📁 6 exemplos funcionais
├── trained_models/              # 🤖 6 modelos ML treinados
├── [51 arquivos .mxl gerados]   # 🎼 Conversões realizadas
└── ml_training/                 # 📊 Dados treinamento ML
```

### `/config/` - Configurações
```
config/
├── auto_learning_config.json    # 🤖 Config aprendizado automático
└── conversion_profiles.json     # 🎼 Perfis conversão Audiveris
```

### `/data/` - Dados do Sistema
```
data/
├── metadata/                    # 📊 Metadados extraídos
│   ├── extracted_metadata.json
│   ├── metadata_database.csv
│   └── demo_export.xlsx
└── temp_file_list.json         # 📋 Lista arquivos temporários
```

### `/logs/` - Logs do Sistema
```
logs/
├── maestro_pipeline_enhanced_20250819_103940.log  # 📝 Log principal
└── [outros 3 logs históricos]
```

### `/temp/` - Arquivos Temporários
```
temp/
├── [PDFs baixados temporariamente]
└── [XMLs intermediários multi-movimento]
```

## 🗂️ Tipos de Arquivo por Categoria

### 🎯 **Para Usuário Final**
- `README.md` + `GUIA_USUARIO.md` - Documentação principal
- `run_pipeline.py` - Script para executar
- `tools/status_check.py` - Verificar funcionamento

### 🔧 **Para Desenvolvedores**
- `src/` - Todo o código principal
- `tests/` - Validação e testes
- `docs/ARQUITETURA.md` - Funcionamento interno

### 📊 **Dados e Resultados**
- `output/` - XMLs gerados e modelos treinados
- `data/` - Metadados e configurações
- `logs/` - Histórico de execuções

### 🤖 **Machine Learning**
- `src/ml/` - Scripts de treinamento e análise
- `output/trained_models/` - Modelos prontos
- `output/ml_training/` - Dados de treinamento

## 📈 Status Atual

✅ **51 arquivos .mxl** gerados com sucesso  
✅ **6 modelos ML** treinados e funcionais  
✅ **15 módulos** principais organizados  
✅ **14 testes** disponíveis para validação  
✅ **3 ferramentas** utilitárias prontas  
✅ **Documentação completa** para usuários leigos  

## 🎯 Próximos Passos para o Usuário

1. **Ler**: `README.md` para visão geral
2. **Seguir**: `GUIA_USUARIO.md` para instalação
3. **Executar**: `python run_pipeline.py --test`
4. **Verificar**: `python tools/status_check.py`
5. **Processar**: Suas 1000 partituras com confiança!