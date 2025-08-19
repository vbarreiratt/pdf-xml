# Soluções para Problemas Comuns

## 🚨 Índice de Problemas

- [Problemas de Instalação](#problemas-de-instalação)
- [Problemas de Configuração](#problemas-de-configuração)  
- [Problemas durante Processamento](#problemas-durante-processamento)
- [Problemas de Performance](#problemas-de-performance)
- [Problemas de Qualidade](#problemas-de-qualidade)
- [Problemas com APIs](#problemas-com-apis)
- [Códigos de Erro](#códigos-de-erro)

---

## 🔧 Problemas de Instalação

### "python: command not found"

**Sintomas:**
```bash
python setup.py
# bash: python: command not found
```

**Causa:** Python não instalado ou não está no PATH

**Soluções:**

```bash
# 1. Tente com python3
python3 setup.py

# 2. No macOS, instale Python:
brew install python3

# 3. No Ubuntu/Debian:
sudo apt update
sudo apt install python3 python3-pip

# 4. No Windows, baixe em: https://python.org
# Marque "Add Python to PATH" na instalação
```

### "java: command not found"

**Sintomas:**
```bash
java -version
# bash: java: command not found
```

**Causa:** Java não instalado

**Soluções:**

```bash
# macOS (com Homebrew):
brew install openjdk@11

# Ubuntu/Debian:
sudo apt update
sudo apt install openjdk-11-jdk

# CentOS/RHEL:
sudo yum install java-11-openjdk-devel

# Windows: baixe em https://adoptopenjdk.net
```

### "Permission denied" durante setup

**Sintomas:**
```bash
python3 setup.py
# PermissionError: [Errno 13] Permission denied
```

**Causa:** Sem permissões para instalar dependências

**Soluções:**

```bash
# 1. Use ambiente virtual (recomendado):
python3 -m venv maestro-env
source maestro-env/bin/activate  # Linux/macOS
# maestro-env\Scripts\activate.bat  # Windows
pip install -r requirements.txt

# 2. Ou instale como usuário:
pip3 install --user -r requirements.txt

# 3. Ou use sudo (não recomendado):
sudo pip3 install -r requirements.txt
```

### Erro ao baixar Audiveris

**Sintomas:**
```bash
ConnectionError: Failed to download audiveris-latest.jar
```

**Causa:** Problemas de conectividade ou firewall

**Soluções:**

```bash
# 1. Baixe manualmente:
wget https://github.com/Audiveris/audiveris/releases/latest/download/audiveris-latest.jar

# 2. Ou com curl:
curl -L -o audiveris-latest.jar https://github.com/Audiveris/audiveris/releases/latest/download/audiveris-latest.jar

# 3. Verifique se funciona:
java -jar audiveris-latest.jar --help
```

---

## ⚙️ Problemas de Configuração

### "AWS credentials not found"

**Sintomas:**
```bash
ClientError: Unable to locate credentials
```

**Causa:** AWS não configurado corretamente

**Diagnóstico:**
```bash
# Verifique configuração atual
aws configure list

# Verifique arquivo de credenciais
cat ~/.aws/credentials
cat ~/.aws/config
```

**Soluções:**

```bash
# 1. Configure AWS CLI:
aws configure
# Digite: Access Key, Secret Key, região (us-east-1), formato (json)

# 2. Ou configure via variáveis de ambiente:
export AWS_ACCESS_KEY_ID=sua_access_key
export AWS_SECRET_ACCESS_KEY=sua_secret_key
export AWS_DEFAULT_REGION=us-east-1

# 3. Teste conexão:
aws s3 ls s3://seu-bucket/

# 4. Se usar perfil específico:
aws configure --profile seu-perfil
# No .env: AWS_PROFILE=seu-perfil
```

### "Google Sheets Permission Denied"

**Sintomas:**
```bash
gspread.exceptions.APIError: 403 Forbidden
```

**Causa:** Service Account sem acesso à planilha

**Diagnóstico:**
```bash
# Verifique se arquivo existe
ls -la service_account.json

# Verifique email da service account
grep client_email service_account.json
```

**Soluções:**

1. **Compartilhar planilha:**
   - Abra sua planilha Google
   - Clique "Compartilhar"
   - Adicione o email da service account (do arquivo JSON)
   - Selecione "Editor"

2. **Verificar URL da planilha:**
   ```bash
   # No .env, URL deve ser assim:
   GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/1ABC123DEF456/edit
   # Não pode ter /edit#gid=0 no final
   ```

3. **Recriar service account:**
   - https://console.cloud.google.com
   - APIs & Serviços > Credenciais
   - Criar > Conta de Serviço
   - Baixar novo JSON

### "Gemini API key invalid"

**Sintomas:**
```bash
google.api_core.exceptions.Unauthenticated: 401 API key not valid
```

**Causa:** Chave de API inválida ou não configurada

**Soluções:**

```bash
# 1. Obter nova chave:
# Acesse: https://makersuite.google.com/app/apikey

# 2. Verificar no .env:
grep GEMINI_API_KEY .env
# Deve começar com: AIzaSy...

# 3. Testar chave:
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"contents":[{"parts":[{"text":"Hello"}]}]}' \
  "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=SUA_CHAVE"
```

### Arquivo .env não encontrado

**Sintomas:**
```bash
FileNotFoundError: .env file not found
```

**Solução:**
```bash
# 1. Copie o template:
cp .env.example .env

# 2. Edite com suas credenciais:
nano .env
# ou: code .env

# 3. Verifique se está correto:
cat .env
```

---

## ⚡ Problemas durante Processamento

### "Audiveris process failed"

**Sintomas:**
```bash
AudiverisError: Process exited with code 1
```

**Diagnósticos:**

```bash
# 1. Teste Audiveris diretamente:
java -jar audiveris-latest.jar --help

# 2. Teste com arquivo específico:
java -jar audiveris-latest.jar -export -output test.mxl arquivo.pdf

# 3. Verifique logs:
tail -50 logs/latest.log | grep -i audiveris
```

**Possíveis causas e soluções:**

1. **Memória insuficiente:**
   ```bash
   # No .env, aumente memória:
   JAVA_OPTS=-Xmx8g -Xms2g
   ```

2. **PDF corrompido:**
   ```bash
   # Verifique o PDF:
   file arquivo.pdf
   pdfinfo arquivo.pdf
   ```

3. **Audiveris travou:**
   ```bash
   # Mate processos pendentes:
   pkill -f audiveris
   
   # Limpe temp:
   rm -rf temp/*.omr temp/*.log
   ```

### "PDF download failed from S3"

**Sintomas:**
```bash
S3Error: NoSuchKey - The specified key does not exist
```

**Diagnósticos:**

```bash
# 1. Liste arquivos no bucket:
aws s3 ls s3://seu-bucket/pdfs/

# 2. Verifique prefixos:
aws s3 ls s3://seu-bucket/ --recursive | grep arquivo

# 3. Teste download manual:
aws s3 cp s3://seu-bucket/pdfs/arquivo.pdf ./teste.pdf
```

**Soluções:**

1. **Arquivo não existe:**
   ```bash
   # Confirme o nome exato:
   aws s3 ls s3://seu-bucket/pdfs/ | grep parte-do-nome
   ```

2. **Prefixo incorreto:**
   ```bash
   # No .env, ajuste:
   S3_PREFIX_PDFS=pdfs/
   # ou: S3_PREFIX_PDFS=documents/music/
   ```

### "Gemini extraction failed"

**Sintomas:**
```bash
GeminiError: Failed to extract metadata after 3 retries
```

**Diagnósticos:**

```bash
# 1. Verifique quota:
# Acesse: https://console.cloud.google.com

# 2. Teste API diretamente:
python3 -c "
import google.generativeai as genai
genai.configure(api_key='sua_chave')
model = genai.GenerativeModel('gemini-1.5-flash')
print('API funcionando')
"
```

**Soluções:**

1. **Quota excedida:**
   - Aguarde reset diário
   - Ou aumente quota no Console

2. **PDF muito grande:**
   ```bash
   # Reduza qualidade das imagens:
   # No config.py, ajuste:
   PDF_DPI=150  # era 300
   ```

### Processo trava sem erro

**Sintomas:** Sistema para de processar sem mensagem de erro

**Diagnósticos:**

```bash
# 1. Verifique processos:
ps aux | grep python
ps aux | grep java

# 2. Verifique recursos:
top
df -h
free -h

# 3. Verifique logs:
tail -100 logs/latest.log
```

**Soluções:**

1. **Falta de memória:**
   ```bash
   # Reduza batch size:
   python3 run_pipeline.py --batch-size 5
   ```

2. **Processo zombie:**
   ```bash
   # Mate processos:
   pkill -f "python.*pipeline"
   pkill -f audiveris
   
   # Reinicie:
   python3 run_pipeline.py --batch-size 5
   ```

---

## 🐌 Problemas de Performance

### Processamento muito lento

**Sintomas:** Menos de 1 arquivo por 10 minutos

**Diagnósticos:**

```bash
# 1. Monitor recursos:
python3 tools/status_check.py --resources

# 2. Verifique gargalos:
iostat 5  # I/O
netstat   # Rede
```

**Soluções:**

1. **CPU limitado:**
   ```bash
   # Reduza concorrência:
   # No config.py:
   MAX_CONCURRENT_PROCESSES=1
   ```

2. **Rede lenta:**
   ```bash
   # Processe localmente:
   python3 run_pipeline.py --no-s3-upload --local-pdfs ./input/
   ```

3. **Disco lento:**
   ```bash
   # Use SSD para temp:
   export TMPDIR=/fast/ssd/path
   ```

### Muitos timeouts

**Sintomas:**
```bash
TimeoutError: Processing timeout after 300 seconds
```

**Soluções:**

```bash
# 1. Aumente timeout:
python3 run_pipeline.py --timeout 600

# 2. Ou no .env:
PROCESSING_TIMEOUT=600

# 3. Para arquivos grandes:
PROCESSING_TIMEOUT=1200
```

---

## 📉 Problemas de Qualidade

### Quality scores muito baixos

**Sintomas:** Todos os arquivos com score < 0.5

**Diagnósticos:**

```bash
# 1. Verifique tipos de PDF:
file output/*.pdf

# 2. Teste conversão manual:
java -jar audiveris-latest.jar -export test.pdf
```

**Possíveis causas:**

1. **PDFs escaneados ruins:**
   - Use apenas PDFs criados digitalmente
   - MuseScore, Sibelius, Finale funcionam melhor

2. **PDFs sem música:**
   - Confirme que contêm notação musical
   - Não apenas texto ou tablaturas

3. **Thresholds muito altos:**
   ```bash
   # Relaxe configuração:
   python3 run_pipeline.py --min-quality 0.3
   ```

### Muitos arquivos marcados para "review"

**Sintomas:** >50% dos arquivos precisam revisão

**Soluções:**

```bash
# 1. Ajuste thresholds:
# No .env:
HUMAN_REVIEW_THRESHOLD=0.5  # era 0.7

# 2. Ou processe só os bons:
python3 run_pipeline.py --min-quality 0.8
```

---

## 🌐 Problemas com APIs

### Erro 429 - Rate Limit

**Sintomas:**
```bash
HTTPError: 429 Too Many Requests
```

**Soluções:**

```bash
# 1. Reduza velocidade:
python3 run_pipeline.py --batch-size 5 --delay 60

# 2. Processe em horários diferentes
# 3. Aguarde reset do limite
```

### Erro 403 - Forbidden

**Sintomas:** Acesso negado às APIs

**Diagnósticos:**

```bash
# 1. Verifique credenciais:
aws sts get-caller-identity

# 2. Teste permissões:
aws s3api get-bucket-location --bucket seu-bucket
```

### Erro 500 - Server Error

**Sintomas:** Erro interno do servidor

**Soluções:**

```bash
# 1. Aguarde e tente novamente
# 2. Use retry automático:
python3 run_pipeline.py --max-retries 5
```

---

## 📋 Códigos de Erro

| Código | Significado | Ação |
|--------|-------------|------|
| `AWS_001` | Credenciais AWS inválidas | Reconfigure AWS CLI |
| `AWS_002` | Bucket não encontrado | Verifique nome no .env |
| `AWS_003` | Arquivo não existe no S3 | Verifique prefixos |
| `GEMINI_001` | API key inválida | Gere nova chave |
| `GEMINI_002` | Quota excedida | Aguarde reset |
| `GEMINI_003` | Arquivo muito grande | Reduza resolução |
| `SHEETS_001` | Permissão negada | Compartilhe planilha |
| `SHEETS_002` | Planilha não encontrada | Verifique URL |
| `AUDIVERIS_001` | Java não encontrado | Instale Java 11+ |
| `AUDIVERIS_002` | Memória insuficiente | Aumente JAVA_OPTS |
| `AUDIVERIS_003` | PDF corrompido | Verifique arquivo |
| `VALIDATION_001` | XML inválido | Arquivo não processável |
| `VALIDATION_002` | Score muito baixo | PDF inadequado |

---

## 🆘 Como Obter Ajuda

### Informações para incluir no pedido de ajuda:

```bash
# 1. Versão do sistema:
python3 --version
java -version

# 2. Sistema operacional:
uname -a  # Linux/macOS
# Windows: systeminfo

# 3. Últimos logs:
tail -50 logs/latest.log

# 4. Configuração (SEM credenciais):
grep -v "API_KEY\|SECRET" .env

# 5. Status do sistema:
python3 tools/status_check.py

# 6. Teste básico:
python3 tests/test_infrastructure.py
```

### Ordem para resolver problemas:

1. **Verifique os logs** primeiro: `tail -50 logs/latest.log`
2. **Execute diagnósticos**: `python3 tools/status_check.py`
3. **Teste componentes individuais**: `python3 tests/test_*.py`
4. **Consulte este guia** para o erro específico
5. **Tente solução mais simples** primeiro
6. **Reinicie processo** se necessário

---

**💡 Lembre-se: A maioria dos problemas são de configuração inicial. Uma vez funcionando, o sistema é bem estável.**