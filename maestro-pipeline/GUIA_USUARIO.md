# Guia Completo do Usuário - Pipeline PDF → MusicXML

## 📖 Índice

1. [Instalação do Zero](#instalação-do-zero)
2. [Configuração Passo-a-Passo](#configuração-passo-a-passo)
3. [Primeiro Uso](#primeiro-uso)
4. [Processamento das Suas Partituras](#processamento-das-suas-partituras)
5. [Interpretando os Resultados](#interpretando-os-resultados)
6. [Monitoramento e Acompanhamento](#monitoramento-e-acompanhamento)
7. [Casos de Uso Comuns](#casos-de-uso-comuns)
8. [Solução de Problemas](#solução-de-problemas)

---

## 🚀 Instalação do Zero

### Pré-requisitos

Antes de começar, você precisa ter:

#### 1. Python 3.9 ou superior
```bash
# Verificar se já tem Python
python3 --version

# Se não tiver, baixe em: https://python.org
```

#### 2. Java 11 ou superior
```bash
# Verificar se já tem Java
java -version

# No macOS (com Homebrew):
brew install openjdk@11

# No Ubuntu/Debian:
sudo apt update
sudo apt install openjdk-11-jdk

# No Windows: baixe em https://adoptopenjdk.net
```

#### 3. AWS CLI configurado
```bash
# Instalar AWS CLI
pip3 install awscli

# Configurar (você precisa das suas credenciais AWS)
aws configure
# Digite: Access Key ID, Secret Access Key, região (us-east-1), formato (json)
```

### Passo 1: Baixar o Sistema

```bash
# 1. Clone o repositório (substitua pela URL real)
git clone https://github.com/seu-usuario/maestro-pipeline.git
cd maestro-pipeline

# 2. Execute a instalação automática
python3 setup.py
```

O que acontece durante a instalação:
- ✅ Verifica se Python e Java estão funcionando
- ✅ Instala todas as bibliotecas necessárias
- ✅ Baixa o Audiveris (ferramenta de conversão de música)
- ✅ Cria todas as pastas necessárias
- ✅ Gera o arquivo `.env.example` com template

---

## ⚙️ Configuração Passo-a-Passo

### Passo 1: Criar arquivo de configuração

```bash
# Copie o template
cp .env.example .env

# Abra para editar (use seu editor preferido)
nano .env
# ou: code .env
# ou: vim .env
```

### Passo 2: Configurar APIs

#### Google Gemini API

1. Acesse: https://makersuite.google.com/app/apikey
2. Crie uma nova API Key
3. Copie e cole no `.env`:

```bash
GEMINI_API_KEY=AIzaSyC_sua_chave_aqui_muito_longa
```

#### Google Sheets API

1. Acesse: https://console.cloud.google.com
2. Crie um novo projeto ou use existente
3. Ative a API "Google Sheets"
4. Crie uma "Service Account":
   - Vá em "Credenciais" > "Criar Credenciais" > "Conta de Serviço"
   - Nome: "maestro-pipeline"
   - Baixe o arquivo JSON
5. Salve o arquivo como `service_account.json` na pasta raiz
6. Crie uma planilha Google nova e compartilhe com o email da service account

### Passo 3: Configurar .env completo

```bash
# API Keys
GEMINI_API_KEY=sua_chave_gemini_aqui
AWS_PROFILE=default

# Google Sheets
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/1a2b3c4d5e6f/edit
GOOGLE_APPLICATION_CREDENTIALS=service_account.json

# AWS S3
S3_BUCKET=nome-do-seu-bucket

# Configurações de qualidade (pode deixar assim)
MIN_QUALITY_SCORE=0.6
RETRY_QUALITY_THRESHOLD=0.4
HUMAN_REVIEW_THRESHOLD=0.7

# Configurações de processamento
BATCH_SIZE=10
MAX_RETRIES=2
PROCESSING_TIMEOUT=300
```

### Passo 4: Testar Configuração

```bash
# Teste 1: Conexão com AWS S3
python3 tests/test_s3.py

# Teste 2: Integração Google Sheets
python3 tests/test_sheets.py

# Se os dois passarem, está pronto para usar!
```

---

## 🎯 Primeiro Uso

### Teste com 1 arquivo

```bash
# Processar um arquivo específico (modo teste)
python run_pipeline.py --single-file "nome-da-partitura" --test --no-s3-upload
```

**Exemplos com arquivos reais do banco:**
```bash
# Teste com partitura específica
python run_pipeline.py --single-file "a-dama-de-espadas__ver=marcilio-lopes" --test --no-s3-upload

# Outro exemplo
python run_pipeline.py --single-file "bonitinha__ver=marcilio-lopes" --test --no-s3-upload
```

**O que acontece:**
1. Sistema baixa o PDF do S3
2. Separa capa das páginas musicais
3. Extrai metadados (compositor, título) da capa
4. Converte páginas musicais para MusicXML
5. Valida qualidade da conversão
6. Salva resultado local e registra na planilha

### Teste com lote pequeno

```bash
# Processar 10 arquivos (modo teste)
python3 run_pipeline.py --batch-size 10 --test --no-s3-upload
```

**Tempo estimado:** 20-30 minutos para 10 arquivos

---

## 🎵 Processamento das Suas Partituras

### Comando Básico (Recomendado para iniciantes)

```bash
# Processar 50 partituras sem upload para S3
python3 run_pipeline.py --batch-size 50 --test --no-s3-upload
```

### Comando para Produção (quando tiver confiança)

```bash
# Processar e fazer upload para S3
python3 run_pipeline.py --batch-size 50 --production
```

### Opções Avançadas

```bash
# Processar a partir de um índice específico
python3 run_pipeline.py --batch-size 30 --start-index 100

# Processar com configurações personalizadas
python3 run_pipeline.py --batch-size 20 --min-quality 0.7 --timeout 600

# Modo debug (muito verboso)
python3 run_pipeline.py --batch-size 5 --debug
```

### Como acompanhar o progresso

#### Em tempo real:
```bash
# Em um terminal, execute:
tail -f logs/latest.log

# Em outro terminal, execute:
python3 tools/status_check.py
```

#### Na planilha Google:
- Abra sua planilha configurada no `.env`
- Veja a aba "status_convert" sendo preenchida automaticamente

---

## 📊 Interpretando os Resultados

### Arquivos Gerados

Após o processamento, você encontrará:

```
output/
├── nome-da-musica-1.mxl          # Arquivo MusicXML
├── nome-da-musica-2.mxl          # Outro arquivo MusicXML
├── ...
```

### Planilha Google

A planilha terá estas colunas:

| Coluna | Significado | Exemplo |
|--------|-------------|---------|
| **timestamp** | Quando foi processado | 2025-08-19 14:30:00 |
| **file_id** | Nome do arquivo original | "valsa-brasileira-op-15" |
| **composer** | Compositor identificado | "Villa-Lobos, Heitor" |
| **title** | Título da obra | "Valsa Brasileira Op. 15" |
| **conversion_status** | Status da conversão | success/failed/retry/review |
| **quality_score** | Nota de qualidade (0-1) | 0.85 |
| **processing_time_seconds** | Tempo para processar | 145 |
| **musicxml_local_path** | Onde salvou no seu PC | output/valsa-brasileira.mxl |

### Como interpretar Quality Score

- **0.90 - 1.00**: 🟢 **EXCELENTE** - Use sem medo, conversão perfeita
- **0.75 - 0.89**: 🟡 **BOA** - Use normalmente, pequenas diferenças
- **0.60 - 0.74**: 🟠 **ACEITÁVEL** - Confira manualmente antes de usar
- **0.00 - 0.59**: 🔴 **RUIM** - Não use, conversão falhou

### Como interpretar Status

- **success** ✅: Conversão bem-sucedida, arquivo pronto para uso
- **retry** 🔄: Sistema tentou corrigir automaticamente (pode estar OK)
- **review** 👁️: Precisa verificar manualmente (quality score baixo)
- **failed** ❌: Conversão falhou completamente

---

## 📈 Monitoramento e Acompanhamento

### Durante o Processamento

#### Terminal 1 - Logs em tempo real:
```bash
tail -f logs/latest.log
```

#### Terminal 2 - Status do sistema:
```bash
# Execute a cada poucos minutos
python3 tools/status_check.py
```

#### Terminal 3 - Contador de arquivos:
```bash
# Quantos XMLs já foram gerados?
ls output/*.mxl | wc -l
```

### Após o Processamento

#### Estatísticas gerais:
```bash
python3 tools/status_check.py --summary
```

#### Limpeza de arquivos temporários:
```bash
python3 tools/cleanup.py
```

---

## 🎯 Casos de Uso Comuns

### Caso 1: Primeira experiência (10-20 arquivos)

```bash
# 1. Teste pequeno para conhecer o sistema
python3 run_pipeline.py --batch-size 10 --test --no-s3-upload

# 2. Aguarde terminar (20-30 minutos)
# 3. Confira os resultados na planilha e pasta output/
# 4. Teste abrir alguns .mxl no MuseScore
```

### Caso 2: Digitalizando acervo pequeno (100-200 arquivos)

```bash
# 1. Processe em lotes de 50
python3 run_pipeline.py --batch-size 50 --test --no-s3-upload

# 2. Aguarde terminar, confira resultados
# 3. Processe próximo lote
python3 run_pipeline.py --batch-size 50 --start-index 50 --test

# 4. Continue até terminar
```

### Caso 3: Acervo grande (1000+ arquivos)

```bash
# 1. Comece com teste pequeno
python3 run_pipeline.py --batch-size 20 --test --no-s3-upload

# 2. Se tudo estiver OK, aumente gradualmente
python3 run_pipeline.py --batch-size 100 --production

# 3. Use processamento noturno para lotes grandes
nohup python3 run_pipeline.py --batch-size 200 --start-index 200 &
```

### Caso 4: Arquivos específicos com problemas

```bash
# Processar apenas arquivos que falharam
python3 run_pipeline.py --retry-failed --test

# Processar com qualidade menor (mais permissivo)
python3 run_pipeline.py --single-file "arquivo-problema" --min-quality 0.4
```

---

## ⚠️ Solução de Problemas

### Problema: "ImportError" ou "ModuleNotFoundError"

**Causa:** Dependências não instaladas

**Solução:**
```bash
pip3 install -r requirements.txt

# Se ainda der erro:
python3 setup.py
```

### Problema: "AWS credentials not found"

**Causa:** AWS não configurado

**Solução:**
```bash
aws configure
# Digite suas credenciais AWS

# Teste:
aws s3 ls s3://seu-bucket/
```

### Problema: "Google Sheets Permission Denied"

**Causa:** Service account não tem acesso à planilha

**Solução:**
1. Abra sua planilha Google
2. Clique em "Compartilhar"
3. Adicione o email da service account (está no arquivo JSON)
4. Dê permissão de "Editor"

### Problema: "Audiveris failed" ou erro de Java

**Causa:** Java não instalado ou versão errada

**Solução:**
```bash
# Verifique versão
java -version

# Se não tiver Java 11+:
# macOS: brew install openjdk@11
# Ubuntu: sudo apt install openjdk-11-jdk

# Teste Audiveris diretamente:
java -jar audiveris-latest.jar --help
```

### Problema: "Gemini API quota exceeded"

**Causa:** Limite de API atingido

**Solução:**
1. Acesse: https://console.cloud.google.com
2. Verifique seu uso de APIs
3. Aguarde reset diário ou aumente quota
4. Reduza batch size: `--batch-size 5`

### Problema: Processamento muito lento

**Possíveis causas e soluções:**

```bash
# 1. Reduza batch size
python3 run_pipeline.py --batch-size 5

# 2. Aumente timeout
python3 run_pipeline.py --timeout 600

# 3. Verifique recursos do sistema
python3 tools/status_check.py --resources
```

### Problema: Quality scores muito baixos

**Causas comuns:**
- PDFs de baixa qualidade (escaneados ruins)
- PDFs não musicais (só texto)
- Partituras manuscritas

**Soluções:**
1. Use apenas PDFs criados digitalmente (MuseScore, Sibelius)
2. Verifique se os PDFs têm notação musical clara
3. Ajuste threshold: `--min-quality 0.4`

---

## 💡 Dicas Importantes

### Custos

- **Google Gemini**: ~$0.01-0.02 por arquivo
- **AWS S3**: ~$0.01-0.02 por arquivo
- **Total estimado**: $0.02-0.05 por conversão

### Performance

- **Arquivos por hora**: ~20-30 (depende da complexidade)
- **Melhor batch size**: 10-20 arquivos
- **Processamento noturno**: Use `nohup` para lotes grandes

### Qualidade

- **PDFs ideais**: Criados digitalmente (MuseScore, Finale, Sibelius)
- **PDFs problemáticos**: Escaneados, manuscritos, só texto
- **Taxa de sucesso esperada**: 70-80% em acervos mistos

### Backup

Sempre faça backup dos seus resultados:
```bash
# Backup da pasta output
tar -czf backup-xmls-$(date +%Y%m%d).tar.gz output/

# Backup da planilha (exporte como CSV)
```

---

## 🎯 Checklist Final

Antes de processar seu acervo completo:

- [ ] ✅ Testou com 1 arquivo
- [ ] ✅ Testou com 10 arquivos  
- [ ] ✅ Planilha Google funcionando
- [ ] ✅ XMLs sendo gerados corretamente
- [ ] ✅ Consegue abrir XMLs no MuseScore
- [ ] ✅ Entendeu como interpretar quality scores
- [ ] ✅ Tem backup do sistema configurado
- [ ] ✅ Sabe onde procurar ajuda se der problema

---

**🎼 Agora você está pronto para digitalizar suas partituras! 🎼**

*Lembre-se: comece pequeno, aprenda com os resultados, depois escale para seu acervo completo.*