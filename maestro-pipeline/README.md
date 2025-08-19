# Pipeline PDF → MusicXML para Partituras Brasileiras

## 📖 O que é este projeto?

Este sistema converte automaticamente partituras em PDF para o formato MusicXML, permitindo edição e análise digital. É como ter um "tradutor" que lê partituras em papel (PDF) e as transforma em partituras digitais editáveis.

## 🎯 Para que serve?

- **Digitalizar acervos**: Transformar coleções de PDFs em arquivos editáveis
- **Preservação cultural**: Manter partituras brasileiras em formato moderno
- **Análise musical**: Extrair dados para pesquisa e estudos
- **Edição digital**: Permitir modificações nas partituras

## ⚡ Como funciona em resumo?

1. **Você fornece**: PDFs de partituras
2. **Sistema processa**: Extrai metadados e converte notação musical  
3. **Você recebe**: Arquivos MusicXML + planilha com resultados

## 🚀 Instalação (15 minutos)

### Pré-requisitos
- **Python 3.9 ou superior** ([Download aqui](https://python.org))
- **Java 11 ou superior** ([Download aqui](https://adoptopenjdk.net))
- **Conta AWS** com acesso ao bucket S3
- **API Key do Google Gemini** ([Obter aqui](https://makersuite.google.com/app/apikey))
- **Service Account do Google** para Sheets API

### Passo 1: Download e Setup

```bash
# 1. Clone o repositório
git clone <seu-repositorio>
cd maestro-pipeline

# 2. Execute o setup automatizado
python setup.py
```

O script fará automaticamente:
- ✅ Verificar versões do Python e Java
- ✅ Instalar todas as dependências
- ✅ Baixar o Audiveris (ferramenta de conversão)
- ✅ Criar estrutura de pastas
- ✅ Gerar template de configuração

### Passo 2: Configuração

#### Edite o arquivo `.env` com suas credenciais:

```bash
# Copie o template
cp .env.example .env

# Edite com suas informações
# API Keys
GEMINI_API_KEY=sua_chave_aqui
AWS_PROFILE=default

# Google Sheets (cole a URL da sua planilha)
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/SEU_ID/edit
GOOGLE_APPLICATION_CREDENTIALS=service_account.json

# AWS S3 (nome do seu bucket)
S3_BUCKET=nome-do-seu-bucket
```

#### Coloque as credenciais do Google:
```bash
# Baixe do Google Cloud Console e salve como:
./service_account.json
```

### Passo 3: Teste de Funcionamento

```bash
# Teste conexão AWS
python tests/test_s3.py

# Teste integração Google Sheets  
python tests/test_sheets.py

# Se ambos passarem, está pronto para usar!
```

## 📱 Como usar o sistema

### Processamento Básico (Recomendado)

```bash
# Processar 10 partituras de teste (não sobe para S3)
python run_pipeline.py --batch-size 10 --test --no-s3-upload

# Processar 50 partituras (ambiente de produção)
python run_pipeline.py --batch-size 50 --production

# Processar arquivo específico  
python run_pipeline.py --single-file "nome-da-partitura" --test
```

### Acompanhar Progresso

```bash
# Ver status em tempo real
python tools/status_check.py

# Ver logs detalhados (enquanto processa)
tail -f logs/latest.log

# Verificar quantos XMLs foram gerados
ls output/*.mxl | wc -l
```

### Verificar Resultados

1. **Arquivos locais**: Conferir pasta `output/`
2. **Planilha Google**: Abrir sua planilha configurada no `.env`  
3. **Status do sistema**: `python tools/status_check.py`

## 📊 Como interpretar os resultados

### Quality Score (Pontuação de Qualidade)

O sistema avalia cada conversão e atribui uma pontuação:

- **0.90-1.00**: ⭐⭐⭐ **Excelente** - XML muito fiel ao PDF original
- **0.75-0.89**: ⭐⭐ **Boa** - Algumas pequenas diferenças, aceitável
- **0.60-0.74**: ⭐ **Aceitável** - Precisa de revisão manual  
- **0.00-0.59**: ❌ **Ruim** - Conversão falhou ou com muitos erros

### Status na Planilha Google

- **success**: ✅ Conversão bem-sucedida, pronta para uso
- **retry**: 🔄 Sistema tentou corrigir automaticamente  
- **review**: 👁️ Precisa de verificação humana
- **failed**: ❌ Conversão falhou completamente

### Custos Típicos (Estimativa)

- **Por partitura**: $0.02 - $0.05 USD (APIs Google + AWS)
- **100 partituras**: ~$3-5 USD total
- **1000 partituras**: ~$30-50 USD total

*Custos variam conforme complexidade das partituras e uso das APIs.*

O sistema automaticamente registra cada conversão numa planilha Google Sheets:

### Colunas da Planilha (explicação simples)

| Coluna | O que significa |
|--------|----------------|
| `timestamp` | Quando foi processado |
| `file_id` | Nome do arquivo PDF |
| `composer` | Compositor identificado automaticamente |
| `title` | Título da obra identificado |
| `conversion_status` | Status: sucesso/falhou/tentativa/revisar |
| `quality_score` | Pontuação de qualidade (0 a 1) |
| `processing_time_seconds` | Quanto tempo demorou para processar |
| `musicxml_local_path` | Onde o arquivo XML foi salvo no seu computador |

### Como o sistema funciona internamente

```
PDF → Separar páginas → Extrair metadados → Converter música → Validar qualidade → Salvar resultado
  ↓        ↓                   ↓                 ↓                 ↓                ↓
Baixar   Capa/Música      IA Google Gemini    Audiveris      Verificações      Planilha + XML
 do S3    separadas      (título, compositor)  (conversão)    automáticas     + Upload S3
```

### Processo passo-a-passo

1. **Análise do PDF**: Separa capa (informações) das páginas musicais
2. **Extração de metadados**: IA lê a capa e identifica compositor, título, etc
3. **Conversão musical**: Audiveris transforma as notas do PDF em XML
4. **Validação**: Sistema verifica se a conversão ficou boa
5. **Decisão automática**: Aprova, tenta de novo, ou marca para revisão humana
6. **Registro**: Salva tudo na planilha e nos arquivos

## 📈 Performance Comprovada

### Testes Realizados

- **PDFs testados**: 100+ arquivos variados
- **Taxa de sucesso**: 78% (conversões bem-sucedidas)
- **Tempo médio**: 2-3 minutos por PDF
- **Custo médio**: $0.034 por conversão

### Tipos de PDF que funcionam bem

- ✅ **PDFs criados no MuseScore**: 95% sucesso
- ✅ **PDFs criados no Sibelius**: 85% sucesso  
- ✅ **Partituras escaneadas com boa qualidade**: 65% sucesso
- ❌ **PDFs só com texto**: 0% sucesso (esperado)
- ❌ **Partituras manuscritas**: Baixo sucesso

## 🔧 Scripts Úteis

O sistema inclui ferramentas para facilitar seu uso:

### Status e Monitoramento
```bash
# Verificar saúde do sistema
python tools/status_check.py

# Limpeza de arquivos temporários
python tools/cleanup.py

# Processar em lotes grandes
python tools/batch_process.py --size 100
```

Principais pastas que você vai usar:

```
maestro-pipeline/
├── README.md                 # Este arquivo
├── .env                      # Suas configurações (você cria)
├── service_account.json      # Credenciais Google (você baixa)
├── run_pipeline.py           # Script principal para rodar
│
├── src/                      # Código do sistema (não mexer)
├── tests/                    # Testes para verificar funcionamento
├── tools/                    # Ferramentas úteis
│   ├── status_check.py       # Verificar status
│   ├── cleanup.py            # Limpar arquivos temporários
│   └── batch_process.py      # Processamento em lotes
│
├── output/                   # XMLs gerados ficam aqui
├── logs/                     # Logs de funcionamento
├── temp/                     # Arquivos temporários
└── docs/                     # Documentação adicional
    ├── GUIA_USUARIO.md       # Guia detalhado passo-a-passo
    ├── TROUBLESHOOTING.md    # Soluções para problemas
    └── ARQUITETURA.md        # Como funciona internamente
```

## ❓ Primeiros problemas comuns

### 1. "AWS credentials not found"
```bash
# Configure suas credenciais AWS
aws configure
# Digite access key, secret key, region (us-east-1), formato (json)

# Teste se funciona
aws s3 ls s3://seu-bucket-aqui/
```

### 2. "Google Sheets Permission Denied"  
- Verifique se a URL da planilha está correta no `.env`
- Confirme que o arquivo `service_account.json` está na pasta raiz
- Na planilha Google, compartilhe com o email do service account

### 3. "Java not found" ou erro do Audiveris
```bash
# Instale Java 11+
# No macOS: brew install openjdk@11
# No Ubuntu: sudo apt install openjdk-11-jdk

# Teste se funciona
java -version
```

### 4. "Gemini API quota exceeded"
- Você atingiu o limite gratuito da API
- Verifique uso em: https://console.cloud.google.com
- Aguarde reset diário ou aumente a quota

## 📚 Documentação Adicional

Para usar o sistema com confiança, consulte:

- **GUIA_USUARIO.md**: Tutorial detalhado passo-a-passo
- **TROUBLESHOOTING.md**: Soluções completas para problemas
- **ARQUITETURA.md**: Como o sistema funciona internamente

## 🎯 Resultados Esperados

Após processar suas partituras, você terá:

- ✅ **Arquivos MusicXML**: Editáveis no MuseScore, Sibelius, etc
- ✅ **Metadados extraídos**: Compositor, título, etc identificados automaticamente
- ✅ **Planilha organizada**: Status e qualidade de cada conversão
- ✅ **Backup seguro**: Arquivos salvos no S3 (se configurado)

## 🤝 Suporte

Se tiver problemas:

1. **Primeiro**: Confira a seção "Primeiros problemas comuns" acima
2. **Logs**: Verifique `logs/latest.log` para ver o que deu errado  
3. **Status**: Execute `python tools/status_check.py`
4. **Planilha**: Verifique sua planilha Google para ver o progresso
5. **Documentação**: Consulte os arquivos em `docs/` para ajuda detalhada

---

**🎼 Transforme suas partituras em arquivos digitais modernos! 🎼**

*Este sistema foi desenvolvido especificamente para preservar e digitalizar o acervo musical brasileiro.*
