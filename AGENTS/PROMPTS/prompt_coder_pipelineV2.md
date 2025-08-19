# Prompt para Agente Coder: Pipeline PDF → MusicXML

## 🎯 **MISSÃO GERAL**

Você deve implementar um pipeline inteligente que converte PDFs de partituras musicais brasileiras em arquivos MusicXML de alta qualidade, com validação automática, correção adaptativa e sistema de aprendizado contínuo.

---

## 📋 **CONTEXTO DO PROJETO**

- **Objetivo**: Construir o maior acervo digital de partituras brasileiras em formato MusicXML
- **Situação atual**: ~1000 PDFs já armazenados no AWS S3 com manifest.json
- **Primeiro flight**: Processar 200 partituras específicas do bucket (VALIDAÇÃO - não fazer upload dos XMLs)
- **Formato dos PDFs**: Primeira página = capa com metadados textuais, páginas seguintes = notação musical
- **Orçamento**: $300 créditos Google Gemini + AWS (custo baixo esperado)
- **Usuário**: Experiência limitada em programação, precisa de instruções claras

---

## 🛠️ **STACK TECNOLÓGICA OBRIGATÓRIA**

### **Ferramentas Gratuitas/Open Source**
- **Python 3.9+** como linguagem principal
- **Audiveris** (Java, open source) para OMR (Optical Music Recognition)
- **pymupdf** para processamento de PDFs
- **OpenCV + PIL** para processamento de imagens
- **music21** para validação e manipulação de MusicXML
- **scikit-learn + XGBoost** para machine learning
- **gspread** para integração Google Sheets
- **google-auth** para autenticação Google

### **Serviços Pagos (já disponíveis)**
- **Google Gemini 1.5 Flash** para extração de metadados
- **AWS S3** para armazenamento
- **AWS DynamoDB** (opcional, para metadados rápidos)
- **Google Sheets API** para logging de conversões

---

## 🏗️ **ARQUITETURA DO PIPELINE**

```
PDF → Classificação → Conversão → Validação → Correção → Aprendizado
  ↓        ↓           ↓          ↓          ↓         ↓
Cache   Gemini+ML   Audiveris    Regras+   2ª pass.  Features
              ↓         ↓        ML        autom.    → Modelos
          Perfil     MusicXML    Score      OK/RETRY  Update
          Target        ↓          ↓          ↓         ↓
                    S3 Upload   Aprovado   Revisão   Retreino
```

### **Fluxo Detalhado (Test Flight - Validação)**
1. **Separação de páginas**: Capa (página 1) vs notação musical (páginas 2+)
2. **Extração Metadados**: Gemini analisa capa para título/compositor/gênero/editora
3. **Conversão**: Audiveris processa APENAS páginas musicais (sem capa)
4. **Validação**: Regras musicais + ML para quality score
5. **Logging**: Registrar tudo no Google Sheets para análise
6. **Arquivo local**: Manter XMLs gerados localmente (NÃO fazer upload para S3 ainda)
7. **Análise**: Avaliar taxa de sucesso antes do pipeline completo

---

## 📝 **MISSÕES ESPECÍFICAS**

### **MISSÃO 1: Setup e Infraestrutura Base**

**O que implementar:**
- [ ] Estrutura de projeto Python organizada
- [ ] Integração com AWS S3 e manifest.json existente
- [ ] Integração com Google Sheets para logging de conversões
- [ ] Download e setup do Audiveris
- [ ] Classe base para gerenciamento de PDFs
- [ ] Sistema básico de logging

**Entregáveis:**
- [ ] `requirements.txt` com todas as dependências
- [ ] `config.py` para configurações (API keys, paths)
- [ ] `s3_manager.py` para operações S3
- [ ] `sheets_logger.py` para logging no Google Sheets
- [ ] `setup_audiveris.py` para instalação automática
- [ ] `.env.example` com todas as variáveis necessárias
- [ ] `README.md` com instruções de setup

**Configurações obrigatórias no .env:**
```bash
# APIs
GEMINI_API_KEY=your_gemini_key_here
AWS_PROFILE=your_aws_profile

# Google Sheets (para logging de conversões)
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/17Vmd0s4jzLSTX8mn9d9DaPG1oZwGvES0xu_Bk8g75h4/edit
GOOGLE_APPLICATION_CREDENTIALS=service_account.json

# Pipeline
BATCH_SIZE=10
MAX_RETRIES=2
```

**Google Sheets - Aba "status_convert" (CRIAR AUTOMATICAMENTE):**
Headers obrigatórios:
- `timestamp` - Data/hora do processamento
- `file_id` - ID único do arquivo (work_slug)
- `composer` - Compositor extraído
- `title` - Título da obra
- `s3_uri` - Localização original no S3
- `pdf_type` - vector/raster/hybrid (detectado)
- `conversion_status` - success/failed/retry/review
- `quality_score` - Score 0-1 da validação
- `processing_time_seconds` - Tempo total de processamento
- `audiveris_warnings` - Número de warnings do Audiveris
- `pages_processed` - Quantas páginas musicais foram processadas
- `gemini_metadata_success` - true/false extração metadados
- `musicxml_local_path` - Caminho local do MusicXML gerado (não S3)
- `upload_to_s3` - false (para este test flight de validação)
- `error_message` - Descrição do erro (se falhou)
- `retry_count` - Quantas tentativas foram feitas
- `human_review_needed` - true/false precisa revisão manual

**Critérios de Sucesso:**
- [ ] Pipeline consegue listar PDFs do S3
- [ ] Audiveris roda sem erros
- [ ] Consegue conectar e escrever no Google Sheets
- [ ] Aba "status_convert" é criada automaticamente
- [ ] Logs são salvos em arquivo E no Google Sheets
- [ ] Usuário consegue seguir README para setup

**Interação com Usuário:**
> 👤 **Sua missão**: 
> 1. Executar `python setup.py` e confirmar que não há erros
> 2. Colocar o arquivo `service_account.json` na pasta raiz do projeto 
> 3. Executar `python test_s3.py` para verificar conexão AWS
> 4. Executar `python test_sheets.py` para verificar criação da aba e escrita no Google Sheets

---

### **MISSÃO 2: Extração de Metadados com Gemini**

**O que implementar:**
- [ ] Separação automática capa vs páginas musicais
- [ ] Integração com Google Gemini 1.5 Flash
- [ ] Prompt específico para formato brasileiro de capas
- [ ] Sistema de cache baseado em hash da capa
- [ ] Tratamento de erros e fallbacks

**Entregáveis:**
- [ ] `pdf_splitter.py` para separar capa das páginas musicais
- [ ] `gemini_extractor.py` otimizado para capas brasileiras
- [ ] `pdf_renderer.py` para conversão PDF→PNG
- [ ] `cache_manager.py` para cache de resultados
- [ ] Prompt otimizado para formato: Compositor - Título - Gênero - Dedicatória - Editora

**Critérios de Sucesso:**
- [ ] Extrai título, compositor, tonalidade da capa
- [ ] Detecta se PDF é vector/raster/híbrido
- [ ] Cache funciona (não reprocessa mesmo PDF)
- [ ] Custo por PDF < $0.05

**Interação com Usuário:**
> 👤 **Sua missão**: Configurar API key do Gemini em `.env`. Executar `python test_gemini.py sample.pdf` e verificar se metadados são extraídos corretamente.

---

### **MISSÃO 3: Conversão PDF→MusicXML**

**O que implementar:**
- [ ] Wrapper Python para Audiveris CLI
- [ ] Processamento APENAS das páginas musicais (sem capa)
- [ ] Classificador de perfis PDF (MuseScore/Sibelius/Scan) das páginas musicais
- [ ] Parâmetros adaptativos por tipo de notação
- [ ] Sistema de timeout e error handling

**Entregáveis:**
- [ ] `audiveris_wrapper.py` que processa páginas 2+ do PDF
- [ ] `pdf_classifier.py` para detectar origem da notação
- [ ] `conversion_profiles.json` com parâmetros otimizados
- [ ] Scripts de teste individuais

**Critérios de Sucesso:**
- [ ] Converte PDFs vector e raster
- [ ] Timeout de 5min por arquivo
- [ ] Logs incluem warnings do Audiveris
- [ ] Taxa de conversão > 60%
- [ ] XMLs são salvos localmente (pasta temp ou output/)
- [ ] NÃO fazer upload para S3 neste flight de validação

**Interação com Usuário:**
> 👤 **Sua missão**: Testar conversão com `python test_conversion.py sample.pdf`. Verificar se arquivo MusicXML é gerado LOCALMENTE e pode ser aberto no MuseScore. NÃO deve haver upload para S3.

---

### **MISSÃO 4: Validação Automática de Qualidade**

**O que implementar:**
- [ ] Validador MusicXML usando music21
- [ ] Checagem de balanceamento rítmico por compasso
- [ ] Validação de estrutura (partes, vozes, ligaduras)
- [ ] Verificação de alcance instrumental
- [ ] Quality score ponderado (0-1)

**Entregáveis:**
- [ ] `musicxml_validator.py` com todas as verificações
- [ ] `quality_metrics.py` para cálculo de scores
- [ ] `validation_rules.json` com thresholds configuráveis
- [ ] Relatório detalhado por arquivo

**Critérios de Sucesso:**
- [ ] Score correlaciona com qualidade perceptível
- [ ] Identifica arquivos problemáticos
- [ ] Tempo de validação < 30s por arquivo
- [ ] Métricas são interpretáveis

**Interação com Usuário:**
> 👤 **Sua missão**: Executar `python validate_samples.py` em 10 MusicXMLs de teste. Verificar se scores fazem sentido comparando com qualidade visual.

---

### **MISSÃO 5: Pipeline Principal e Sistema de Correção**

**O que implementar:**
- [ ] Orquestrador principal do pipeline
- [ ] Sistema de 2ª passada para casos medianos
- [ ] Decisões automáticas (Aprovar/Retry/Revisar)
- [ ] Batch processing com controle de concorrência
- [ ] Atualização automática do manifest E Google Sheets
- [ ] Logging completo de cada conversão

**Entregáveis:**
- [ ] `pipeline.py` com classe principal
- [ ] `batch_processor.py` para processamento em lotes
- [ ] `decision_engine.py` para lógica de aprovação
- [ ] `sheets_logger.py` integrado em todo o pipeline
- [ ] Dashboard simples de acompanhamento

**Critérios de Sucesso:**
- [ ] Processa lotes de 10-50 PDFs automaticamente
- [ ] Sistema de retry funciona
- [ ] Manifest é atualizado corretamente
- [ ] CADA conversão é logada no Google Sheets em tempo real
- [ ] XMLs são mantidos localmente para análise (NÃO upload S3)
- [ ] Usuário consegue acompanhar progresso tanto por logs quanto pela planilha
- [ ] Planilha mostra estatísticas de sucesso/falha em tempo real

**Interação com Usuário:**
> 👤 **Sua missão**: 
> 1. Executar `python pipeline.py --batch-size 10 --test-flight --no-s3-upload` com as primeiras 10 partituras
> 2. Acompanhar logs E abrir a planilha Google Sheets para ver os registros sendo criados em tempo real
> 3. Verificar XMLs gerados localmente (pasta output/ ou similar)
> 4. NÃO deve haver uploads de XML para S3 nesta fase

---

### **MISSÃO 6: Machine Learning e Aprendizado**

**O que implementar:**
- [ ] Extrator de features dos PDFs e MusicXMLs
- [ ] Classificador de quality score (LogReg/XGBoost)
- [ ] Sistema de coleta de dados para retreino
- [ ] Active learning para priorizar revisão humana
- [ ] Retreino automático semanal

**Entregáveis:**
- [ ] `feature_extractor.py` com features engineered
- [ ] `ml_models.py` com treino e predição
- [ ] `active_learning.py` para seleção de amostras
- [ ] Pipeline de retreino automático

**Critérios de Sucesso:**
- [ ] Modelo melhora com mais dados
- [ ] Active learning reduz trabalho manual
- [ ] Features são informativas
- [ ] Retreino é estável

**Interação com Usuário:**
> 👤 **Sua missão**: Rodar pipeline nas 200 partituras do test flight, rotular 50 casos manualmente usando `python label_interface.py`, depois executar retreino com `python retrain_models.py`.

---

### **MISSÃO 7: Interface de Revisão e Monitoramento**

**O que implementar:**
- [ ] Interface web simples para revisão manual
- [ ] Dashboard com métricas em tempo real
- [ ] Sistema de export de resultados
- [ ] Backup automático e versionamento
- [ ] Documentação completa do usuário

**Entregáveis:**
- [ ] `review_interface.py` (Flask app simples)
- [ ] `dashboard.py` com métricas visuais
- [ ] `export_tools.py` para relatórios
- [ ] `user_guide.md` completo

**Critérios de Sucesso:**
- [ ] Interface funciona em browser local
- [ ] Usuário consegue aprovar/rejeitar rapidamente
- [ ] Métricas são atualizadas em tempo real
- [ ] Documentação está completa

**Interação com Usuário:**
> 👤 **Sua missão**: Abrir `http://localhost:5000` e revisar primeiros 20 casos. Usar dashboard para acompanhar progresso geral do projeto.

---

## 📊 **ESTRUTURA DE ARQUIVOS OBRIGATÓRIA**

```
maestro-pipeline/
├── README.md
├── requirements.txt
├── config.py
├── .env.example
├── service_account.json (usuário adicionará após setup)
├── src/
│   ├── __init__.py
│   ├── s3_manager.py
│   ├── sheets_logger.py
│   ├── gemini_extractor.py
│   ├── audiveris_wrapper.py
│   ├── musicxml_validator.py
│   ├── pipeline.py
│   ├── ml_models.py
│   └── utils/
├── tests/
│   ├── test_s3.py
│   ├── test_sheets.py
│   ├── test_gemini.py
│   ├── test_conversion.py
│   └── validate_samples.py
├── data/
│   ├── profiles/
│   ├── models/
│   └── samples/
├── logs/
├── scripts/
│   ├── setup.py
│   ├── batch_process.py
│   └── retrain_models.py
└── web/
    ├── review_interface.py
    └── dashboard.py
```

---

## 🎯 **CRITÉRIOS DE SUCESSO GLOBAIS**

### **Performance**
- [ ] Taxa de conversão bem-sucedida > 75%
- [ ] Tempo médio por PDF < 3 minutos
- [ ] Custo por conversão < $0.05
- [ ] Uptime do pipeline > 95%
- [ ] 100% das conversões logadas no Google Sheets em tempo real

### **Qualidade**
- [ ] False positive rate < 5% (aprovados incorretamente)
- [ ] Quality score correlaciona com avaliação manual
- [ ] Sistema aprende e melhora continuamente
- [ ] Metadados extraídos são > 90% corretos

### **Usabilidade**
- [ ] Usuário consegue rodar pipeline sem assistência
- [ ] Setup inicial < 30 minutos
- [ ] Interface de revisão é intuitiva
- [ ] Documentação está completa e clara

### **Escalabilidade**
- [ ] Processa 1000+ PDFs sem intervenção
- [ ] Sistema suporta crescimento para 10k+ arquivos
- [ ] Custos escalam linearmente
- [ ] Backup e recovery funcionam

---

## 📋 **DIRETRIZES PARA IMPLEMENTAÇÃO**

### **Código**
- **Documentação**: Todos os métodos devem ter docstrings claras
- **Error Handling**: Try/catch em todas as operações críticas
- **Logging**: Logs informativos em cada etapa
- **Configuração**: Tudo configurável via arquivos/environment
- **Testes**: Pelo menos 1 teste por componente principal

### **Organização**
- **Commits Pequenos**: Uma funcionalidade por commit
- **Branches**: main + develop + feature branches
- **Versionamento**: Semantic versioning (v1.0.0)
- **Dependencies**: Pin versions específicas
- **Environment**: .env para secrets, config.py para parâmetros

### **Usuário Final**
- **README Completo**: Setup passo-a-passo
- **Scripts Helper**: setup.py, test.py, run.py
- **Troubleshooting**: Seção com problemas comuns
- **Examples**: Pelo menos 3 exemplos funcionais
- **FAQ**: Perguntas frequentes antecipadas

---

## 🚀 **ENTREGA FINAL ESPERADA**

Ao final de todas as missões, o usuário deve ter:

1. **Pipeline funcional** processando seus 1000 PDFs
2. **Interface de revisão** para casos duvidosos
3. **Dashboard** com progresso e métricas
4. **Sistema aprendendo** automaticamente
5. **Documentação completa** para manutenção
6. **Backup** de todos os dados importantes

**Comando final**: `python run_full_pipeline.py --test-flight-200 --no-s3-upload`

**Resultado esperado**: 
- ~150+ partituras convertidas em MusicXML localmente (das 200 do test flight)
- Metadados estruturados extraídos das capas e logados no Google Sheets
- Análise completa de taxa de sucesso/falha para validação do pipeline
- XMLs mantidos localmente para revisão antes da implementação em produção
- Sistema validado e pronto para escalar com upload S3 na próxima fase

---

## ⚠️ **NOTAS IMPORTANTES PARA O CODER**

1. **Test Flight = Validação**: Processar 200 partituras LOCALMENTE, NÃO fazer upload dos XMLs para S3
2. **Formato específico**: PDFs têm capa textual (página 1) + notação musical (páginas 2+)
3. **Separação obrigatória**: Gemini processa capa, Audiveris processa só páginas musicais
4. **Google Sheets obrigatório**: TODA conversão deve ser logada na aba "status_convert"
5. **Arquivos locais**: XMLs gerados ficam em pasta local (output/ ou temp/) para análise
6. **Flag --no-s3-upload**: Implementar flag para desabilitar upload S3 nesta fase
7. **Criar aba automaticamente**: Se "status_convert" não existir, criar com headers definidos
8. **Service account**: Usuário colocará service_account.json após primeira execução
9. **Logging duplo**: Logs em arquivo E em Google Sheets para acompanhamento
10. **Usuário tem experiência limitada**: Instruções devem ser step-by-step
11. **Ambiente Linux/Mac**: Foque em comandos Unix
12. **Budget limitado**: Otimize para menor custo possível
13. **Dados reais**: Teste sempre com PDFs do usuário
14. **Iterativo**: Entregue missão por missão, valide antes de continuar
15. **Backup**: Sempre fazer backup antes de mudanças grandes
16. **Rollback**: Plano B para cada componente crítico

**Boa sorte! 🎵**