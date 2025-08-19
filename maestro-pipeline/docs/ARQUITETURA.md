# Como Funciona o Pipeline Internamente

## 🏗️ Visão Geral da Arquitetura

O sistema é composto por 6 módulos principais que trabalham em sequência para converter PDFs musicais em MusicXML de alta qualidade.

```
PDF Input → S3 Manager → PDF Splitter → Gemini Extractor → Audiveris → Validator → Output
    ↓           ↓            ↓              ↓              ↓         ↓        ↓
  Bucket     Download    Capa/Música    Metadados      OMR       Qualidade  XML+Log
```

---

## 📦 Módulos Principais

### 1. S3 Manager (Gerenciador de Arquivos)

**Arquivo:** `src/s3_manager.py`

**O que faz:** Gerencia toda interação com Amazon S3

**Como funciona:**
```python
# Baixa PDF do bucket
pdf_data = s3_manager.download_file("bucket/pdfs/musica.pdf")

# Faz upload do XML gerado
s3_manager.upload_file("output/musica.mxl", "bucket/musicxml/musica.mxl")

# Atualiza manifest com status
s3_manager.update_manifest(file_id, status="success")
```

**Tecnologia:** 
- `boto3` (biblioteca Python para AWS)
- Autenticação via AWS CLI ou IAM roles

**Configurações importantes:**
- `S3_BUCKET`: Nome do bucket
- `S3_PREFIX_PDFS`: Pasta dos PDFs (ex: "pdfs/")
- `S3_PREFIX_MUSICXML`: Pasta dos XMLs (ex: "musicxml/")

### 2. PDF Splitter (Separador de Páginas)

**Arquivo:** `src/pdf_splitter.py`

**O que faz:** Separa a capa (metadados) das páginas musicais

**Como funciona:**

```python
# Analisa PDF e identifica páginas
pages_info = splitter.analyze_pdf("musica.pdf")

# Resultado típico:
# {
#   "cover_page": 0,           # Primeira página = capa
#   "music_pages": [1, 2, 3],  # Páginas 2-4 = música  
#   "total_pages": 4
# }

# Extrai páginas separadamente
cover_image = splitter.extract_cover("musica.pdf", page=0)
music_pdf = splitter.extract_music_pages("musica.pdf", pages=[1,2,3])
```

**Algoritmo de detecção:**
1. **Análise de conteúdo**: Procura por texto vs. notação musical
2. **Densidade de elementos**: Páginas musicais têm mais elementos gráficos
3. **Padrões visuais**: Identifica pautas, claves, notas
4. **Heurísticas**: Primeira página geralmente é capa

**Tecnologia:**
- `PyMuPDF` para manipulação de PDF
- `OpenCV` para análise de imagem
- `PIL` para processamento

### 3. Gemini Extractor (Extrator de Metadados)

**Arquivo:** `src/gemini_analyzer.py`

**O que faz:** Extrai informações da capa usando IA

**Como funciona:**

```python
# Converte capa para imagem
cover_image = pdf_splitter.extract_cover("musica.pdf")

# Envia para Gemini com prompt específico
metadata = gemini_extractor.extract_metadata(cover_image)

# Resultado típico:
# {
#   "composer": "Villa-Lobos, Heitor",
#   "title": "Bachianas Brasileiras No. 5",
#   "opus": "Op. 5",
#   "key": "A menor",
#   "genre": "Música de Câmara",
#   "publisher": "Editora Musical Brasileira",
#   "year": "1938"
# }
```

**Prompt otimizado para música brasileira:**
```
Analise esta capa de partitura musical brasileira e extraia:
- Compositor (formato: Sobrenome, Nome)
- Título completo da obra
- Opus ou número (se houver)
- Tonalidade (se indicada)
- Gênero musical (Choro, Samba, Valsa, etc.)
- Editora (se visível)
- Ano de publicação (se visível)

Responda em JSON formato válido.
```

**Tecnologia:**
- Google Gemini 1.5 Flash (multimodal)
- Processamento de imagem + texto
- Custo: ~$0.01 por análise

### 4. Audiveris Wrapper (Conversão OMR)

**Arquivo:** `src/audiveris_wrapper.py`

**O que faz:** Converte notação musical para MusicXML

**Como funciona:**

```python
# Processa apenas páginas musicais (sem capa)
music_pdf = "temp/musica_music_only.pdf"

# Chama Audiveris via linha de comando
result = audiveris_wrapper.convert_to_musicxml(
    input_pdf=music_pdf,
    output_path="output/musica.mxl"
)
```

**Processo interno:**
1. **Pré-processamento**: Otimiza PDF para OMR
   - Ajusta DPI (300 recomendado)
   - Limpa ruídos da imagem
   - Melhora contraste

2. **Chamada Audiveris:**
   ```bash
   java -Xmx4g -jar audiveris-latest.jar \
        -export \
        -output musica.mxl \
        musica_music_only.pdf
   ```

3. **Pós-processamento**: Valida XML gerado

**Tecnologia:**
- Audiveris 5.6+ (Open Source OMR)
- Java 11+ (requisito do Audiveris)
- OpenCV para pré-processamento

**Configurações:**
- `JAVA_OPTS`: Memória para Java (ex: -Xmx4g)
- `AUDIVERIS_JAR_PATH`: Caminho para audiveris.jar

### 5. MusicXML Validator (Validador de Qualidade)

**Arquivo:** `src/musicxml_validator.py`

**O que faz:** Avalia qualidade da conversão

**Como funciona:**

```python
# Carrega XML gerado
xml_content = validator.load_musicxml("musica.mxl")

# Executa múltiplas validações
quality_report = validator.validate_comprehensive(xml_content)

# Resultado típico:
# {
#   "overall_score": 0.85,
#   "structure_score": 0.90,
#   "notes_score": 0.88,
#   "timing_score": 0.82,
#   "metadata_score": 0.85,
#   "issues": [
#     {"type": "warning", "message": "Some notes may have timing issues"},
#     {"type": "info", "message": "Metadata incomplete but acceptable"}
#   ]
# }
```

**Critérios de validação:**

1. **Estrutura XML (25% do score):**
   - XML bem formado
   - Schema MusicXML válido
   - Elementos obrigatórios presentes

2. **Conteúdo Musical (35% do score):**
   - Notas identificadas corretamente
   - Durações proporcionais
   - Claves e armaduras consistentes

3. **Timing e Ritmo (25% do score):**
   - Compassos balanceados
   - Tempos corretos por compasso
   - Sincronização entre vozes

4. **Metadados (15% do score):**
   - Título presente
   - Compositor identificado
   - Informações básicas

**Tecnologia:**
- `music21` (biblioteca MIT para análise musical)
- Validação de schema XML
- Análise estatística de conteúdo

### 6. Sheets Logger (Registrador de Resultados)

**Arquivo:** `src/sheets_metadata_logger.py`

**O que faz:** Registra tudo numa planilha Google

**Como funciona:**

```python
# Conecta à planilha
sheets_logger = SheetsMetadataLogger(
    sheet_url="https://docs.google.com/spreadsheets/d/ABC123/edit",
    credentials="service_account.json"
)

# Registra resultado
sheets_logger.log_conversion_result({
    "timestamp": "2025-08-19 14:30:00",
    "file_id": "bachianas-5-villa-lobos",
    "composer": "Villa-Lobos, Heitor", 
    "title": "Bachianas Brasileiras No. 5",
    "conversion_status": "success",
    "quality_score": 0.85,
    "processing_time_seconds": 142,
    "musicxml_local_path": "output/bachianas-5.mxl"
})
```

**Estrutura da planilha:**
- **Worksheet**: "status_convert" (criada automaticamente)
- **Colunas**: timestamp, file_id, composer, title, etc.
- **Formatação**: Cores automáticas por status
- **Filtros**: Permite análise fácil dos resultados

**Tecnologia:**
- `gspread` (biblioteca para Google Sheets)
- Google Service Account para autenticação
- API Google Sheets v4

---

## 🔄 Fluxo de Processamento Detalhado

### Fase 1: Inicialização

```python
# 1. Carrega configurações
config = load_config(".env")

# 2. Inicializa módulos
s3_manager = S3Manager(bucket=config.S3_BUCKET)
pdf_splitter = PDFSplitter()
gemini_extractor = GeminiExtractor(api_key=config.GEMINI_API_KEY)
audiveris = AudiverisWrapper(jar_path=config.AUDIVERIS_JAR_PATH)
validator = MusicXMLValidator()
sheets_logger = SheetsLogger(sheet_url=config.GOOGLE_SHEET_URL)

# 3. Verifica conectividade
test_connections()
```

### Fase 2: Download e Preparação

```python
# Para cada arquivo no lote
for file_id in batch_files:
    # 1. Baixa PDF do S3
    pdf_path = s3_manager.download_file(f"pdfs/{file_id}.pdf")
    
    # 2. Análise inicial
    file_info = pdf_splitter.analyze_pdf(pdf_path)
    
    # 3. Log início do processamento
    sheets_logger.log_processing_start(file_id, file_info)
```

### Fase 3: Separação e Extração

```python
    # 4. Separa capa e páginas musicais
    cover_image = pdf_splitter.extract_cover(pdf_path, page=file_info.cover_page)
    music_pdf = pdf_splitter.extract_music_pages(pdf_path, pages=file_info.music_pages)
    
    # 5. Extrai metadados da capa
    metadata = gemini_extractor.extract_metadata(cover_image)
    
    # 6. Log metadados extraídos
    sheets_logger.update_metadata(file_id, metadata)
```

### Fase 4: Conversão OMR

```python
    # 7. Converte páginas musicais para MusicXML
    conversion_result = audiveris.convert_to_musicxml(
        input_pdf=music_pdf,
        output_path=f"output/{file_id}.mxl"
    )
    
    # 8. Verifica se conversão teve sucesso
    if not conversion_result.success:
        sheets_logger.log_conversion_failure(file_id, conversion_result.error)
        continue
```

### Fase 5: Validação e Qualidade

```python
    # 9. Valida qualidade do XML gerado
    xml_path = f"output/{file_id}.mxl"
    quality_report = validator.validate_comprehensive(xml_path)
    
    # 10. Toma decisão baseada na qualidade
    decision = decision_engine.evaluate_quality(quality_report)
    
    # Possíveis decisões:
    # - "approve": Quality score >= 0.7
    # - "retry": 0.4 <= Quality score < 0.7  
    # - "review": Quality score < 0.4
```

### Fase 6: Finalização

```python
    # 11. Upload para S3 (se configurado)
    if config.ENABLE_S3_UPLOAD and decision == "approve":
        s3_manager.upload_musicxml(xml_path, f"musicxml/{file_id}.mxl")
    
    # 12. Log resultado final
    sheets_logger.log_conversion_complete(file_id, {
        "metadata": metadata,
        "quality_report": quality_report,
        "decision": decision,
        "processing_time": time.time() - start_time
    })
    
    # 13. Limpeza
    cleanup_temp_files(file_id)
```

---

## 🧠 Sistema de Decisão Inteligente

### Decision Engine

**Arquivo:** `src/decision_engine.py`

O sistema toma decisões automáticas baseadas na qualidade:

```python
def evaluate_quality(quality_report, config):
    score = quality_report.overall_score
    
    if score >= config.MIN_QUALITY_SCORE:
        return {
            "decision": "approve",
            "action": "upload_to_s3",
            "human_review": False
        }
    
    elif score >= config.RETRY_QUALITY_THRESHOLD:
        return {
            "decision": "retry",
            "action": "reprocess_with_different_settings", 
            "human_review": False
        }
    
    else:
        return {
            "decision": "review",
            "action": "flag_for_manual_inspection",
            "human_review": True
        }
```

### Retry Logic (Tentativas Automáticas)

Quando um arquivo precisa ser reprocessado:

1. **Ajustes de configuração:**
   - Aumenta DPI do PDF (300 → 400)
   - Modifica pré-processamento de imagem
   - Usa parâmetros diferentes do Audiveris

2. **Máximo de tentativas:** 3 por arquivo

3. **Backoff exponencial:** Aguarda entre tentativas

---

## 📊 Gerenciamento de Performance

### Processamento em Lote

```python
# Processa múltiplos arquivos simultaneamente
batch_processor = BatchProcessor(
    batch_size=config.BATCH_SIZE,
    max_concurrent=config.MAX_CONCURRENT_PROCESSES
)

# Divide trabalho em chunks
for batch in batch_processor.create_batches(file_list):
    results = batch_processor.process_batch_parallel(batch)
```

### Otimizações de Memória

1. **Streaming de arquivos grandes:** PDFs são processados em partes
2. **Cleanup automático:** Arquivos temporários removidos após cada arquivo
3. **Garbage collection:** Força limpeza de memória entre lotes

### Cache Inteligente

```python
# Cache de resultados Gemini (metadados caros)
metadata_cache = MetadataCache(ttl=3600)  # 1 hora

# Evita reprocessar arquivos já convertidos
conversion_cache = ConversionCache(
    cache_key=lambda pdf: hash_file(pdf),
    storage="local_db"
)
```

---

## 🔒 Tratamento de Erros

### Hierarquia de Exceções

```python
# Exceções customizadas para cada módulo
class PipelineError(Exception): pass

class S3Error(PipelineError): pass
class PDFProcessingError(PipelineError): pass  
class GeminiError(PipelineError): pass
class AudiverisError(PipelineError): pass
class ValidationError(PipelineError): pass
class SheetsError(PipelineError): pass
```

### Recovery Strategies

1. **Retry automático:** Para erros temporários (rede, API limits)
2. **Fallback graceful:** Continua processamento mesmo com falhas parciais
3. **Circuit breaker:** Para APIs que falham repetidamente
4. **Dead letter queue:** Arquivos que falharam múltiplas vezes

---

## 📈 Métricas e Monitoramento

### Coleta de Métricas

```python
# Métricas coletadas automaticamente
metrics = {
    "processing_time_per_file": [],
    "quality_scores_distribution": [],
    "success_rate_by_file_type": {},
    "api_costs_breakdown": {},
    "error_rates_by_module": {}
}
```

### Dashboard em Tempo Real

**Arquivo:** `web/dashboard.py` (em desenvolvimento)

- Visualização de progresso do lote atual
- Estatísticas de qualidade em tempo real
- Alertas para erros ou performance ruim
- Previsão de tempo para completar lote

---

## 🔧 Configuração e Personalização

### Perfis de Conversão

**Arquivo:** `conversion_profiles.json`

```json
{
    "high_quality": {
        "pdf_dpi": 400,
        "audiveris_settings": "--quality-mode high",
        "min_quality_threshold": 0.8
    },
    
    "fast_mode": {
        "pdf_dpi": 200, 
        "audiveris_settings": "--speed-mode",
        "min_quality_threshold": 0.6
    },
    
    "brazilian_music": {
        "gemini_prompt": "specialized_brazilian_prompt.txt",
        "metadata_fields": ["composer", "genre", "year", "region"],
        "validation_rules": "brazilian_music_rules.py"
    }
}
```

### Extensibilidade

O sistema foi projetado para fácil extensão:

1. **Novos extractors:** Plugin system para diferentes tipos de metadados
2. **Validadores customizados:** Rules engines específicos por gênero
3. **Outputs alternativos:** Além de MusicXML (MIDI, ABC notation, etc.)
4. **Storage backends:** Além de S3 (Google Drive, local, etc.)

---

**🏗️ Esta arquitetura garante robustez, escalabilidade e manutenibilidade do sistema de conversão de partituras.**