"""Edge-TTS voiceover generator with word-level Karaoke timestamps & retries."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

import edge_tts


_TECH_PHRASE_MAP: list[tuple[str, str]] = [
    # SQL & Window Functions
    (r"\bROW_NUMBER\s*\(\s*\)", "row number"),
    (r"\bROW_NUMBER\b", "row number"),
    (r"\bDENSE_RANK\s*\(\s*\)", "dense rank"),
    (r"\bDENSE_RANK\b", "dense rank"),
    (r"\bPERCENT_RANK\s*\(\s*\)", "percent rank"),
    (r"\bRANK\s*\(\s*\)", "rank"),
    (r"\bOVER\s*\(\s*\)", "over"),
    (r"\bCOUNT\s*\(\s*\*\s*\)", "count star"),
    (r"\bSELECT\s+\*", "select star"),
    (r"\bO\s*\(\s*log\s*n\s*\)", "O log n"),
    (r"\bO\s*\(\s*n\^?2\s*\)", "O n squared"),
    (r"\bO\s*\(\s*1\s*\)", "O of 1"),
    (r"\bDESC\b", "descending"),
    (r"\bASC\b", "ascending"),
    (r"\bNoSQL\b", "no sequel"),
    (r"\bSQLX\b", "sequel X"),
    (r"\bSQL\b", "sequel"),
    # Data Engineering & Warehousing
    (r"\bOLAP\b", "oh lap"),
    (r"\bOLTP\b", "oh L T P"),
    (r"\bELT\b", "E L T"),
    (r"\bETL\b", "E T L"),
    (r"\bCDC\b", "C D C"),
    (r"\bSCD2\b", "S C D type 2"),
    (r"\bSCD\b", "S C D"),
    (r"\bDAGs\b", "dags"),
    (r"\bDAG\b", "dag"),
    (r"\bXCom\b", "X com"),
    (r"\bUDFs\b", "U D Fs"),
    (r"\bUDF\b", "U D F"),
    (r"\bWAL\b", "W A L"),
    (r"\bACID\b", "acid"),
    (r"\bSLAs\b", "S L As"),
    (r"\bSLA\b", "S L A"),
    (r"\bKPIs\b", "K P Is"),
    (r"\bKPI\b", "K P I"),
    (r"\bMDM\b", "M D M"),
    (r"\bDWH\b", "data warehouse"),
    (r"\bDLQ\b", "dead letter queue"),
    (r"\bSMJ\b", "sort merge join"),
    (r"\bMPP\b", "M P P"),
    (r"\bdbt\b", "D B T"),
    (r"\bPySpark\b", "pie spark"),
    (r"\bPyIceberg\b", "pie iceberg"),
    (r"\bBI\b", "B I"),
    # Cloud, Infra, Security & Networking
    (r"\bAWS\b", "A W S"),
    (r"\bGCP\b", "G C P"),
    (r"\bADLS\b", "A D L S"),
    (r"\bS3\b", "S 3"),
    (r"\bEC2\b", "E C 2"),
    (r"\bECS\b", "E C S"),
    (r"\bEKS\b", "E K S"),
    (r"\bEMR\b", "E M R"),
    (r"\bIAM\b", "I A M"),
    (r"\bKMS\b", "K M S"),
    (r"\bVPC\b", "V P C"),
    (r"\bDNS\b", "D N S"),
    (r"\bCDN\b", "C D N"),
    (r"\bTLS\b", "T L S"),
    (r"\bSSL\b", "S S L"),
    (r"\bHTTPS\b", "H T T P S"),
    (r"\bHTTP\b", "H T T P"),
    (r"\bgRPC\b", "G R P C"),
    (r"\bCI/CD\b", "C I C D"),
    (r"\bRBAC\b", "R B A C"),
    (r"\bABAC\b", "A B A C"),
    (r"\bRLS\b", "row level security"),
    (r"\bCLS\b", "column level security"),
    (r"\bPII\b", "P I I"),
    (r"\bGDPR\b", "G D P R"),
    (r"\bHIPAA\b", "hippa"),
    (r"\bRBI\b", "R B I"),
    (r"\bSOC2\b", "sock 2"),
    (r"\bMFA\b", "M F A"),
    (r"\bOTP\b", "O T P"),
    (r"\bSSO\b", "S S O"),
    (r"\bJWT\b", "J W T"),
    (r"\bOAuth\b", "oh auth"),
    (r"\bCIDR\b", "cider"),
    (r"\bURI\b", "U R I"),
    (r"\bURL\b", "U R L"),
    (r"\bIP\b", "I P"),
    # Banking & Finance
    (r"\bUPI\b", "U P I"),
    (r"\bCBS\b", "core banking"),
    (r"\bIMPS\b", "I M P S"),
    (r"\bNEFT\b", "N E F T"),
    (r"\bRTGS\b", "R T G S"),
    (r"\bUTR\b", "U T R"),
    (r"\bKYC\b", "K Y C"),
    (r"\bAML\b", "A M L"),
    (r"\bT\+0\b", "T plus zero"),
    (r"\bT\+1\b", "T plus one"),
    (r"\bYoY\b", "year over year"),
    (r"\bQoQ\b", "quarter over quarter"),
    (r"\bMoM\b", "month over month"),
    # AI, Formats & General Dev
    (r"\bLLMs\b", "L L Ms"),
    (r"\bLLM\b", "L L M"),
    (r"\bRAG\b", "rag"),
    (r"\bMCP\b", "M C P"),
    (r"\bGPUs?\b", "G P U"),
    (r"\bCPUs?\b", "C P U"),
    (r"\bRAM\b", "ram"),
    (r"\bSSD\b", "S S D"),
    (r"\bVRAM\b", "V ram"),
    (r"\bOOM\b", "out of memory"),
    (r"\bQPS\b", "Q P S"),
    (r"\bTPS\b", "T P S"),
    (r"\bTTL\b", "T T L"),
    (r"\bJSONB\b", "jason B"),
    (r"\bJSON\b", "jason"),
    (r"\bYAML\b", "yammel"),
    (r"\bTOML\b", "tommel"),
    (r"\bXML\b", "X M L"),
    (r"\bCSV\b", "C S V"),
    (r"\bTSV\b", "T S V"),
    (r"\bAPIs\b", "A P Is"),
    (r"\bAPI\b", "A P I"),
    (r"\bSDK\b", "S D K"),
    (r"\bCLI\b", "C L I"),
    (r"\bORM\b", "O R M"),
    (r"\bUUID\b", "U U I D"),
    (r"\bIDs\b", "I Ds"),
    (r"\bID\b", "I D"),
    (r"\bDB\b", "database"),
    (r"\bPRs\b", "P Rs"),
    (r"\bPR\b", "P R"),
    (r"\bNLP\b", "N L P"),
    # SQL & Relational Extras
    (r"\bCTEs\b", "C T Es"),
    (r"\bCTE\b", "C T E"),
    (r"\bUDTF\b", "U D T F"),
    (r"\bDDL\b", "D D L"),
    (r"\bDML\b", "D M L"),
    (r"\bDCL\b", "D C L"),
    (r"\bTCL\b", "T C L"),
    (r"\bMVCC\b", "M V C C"),
    (r"\bPK\b", "primary key"),
    (r"\bFK\b", "foreign key"),
    (r"\bUK\b", "unique key"),
    (r"\bORC\b", "O R C"),
    (r"\bAvro\b", "avro"),
    # Analytics & Business KPIs
    (r"\bSKU\b", "S K U"),
    (r"\bGMV\b", "G M V"),
    # Modern DE, Cloud, AI & Pronunciation Fixes (Stop spelling/misreading!)
    (r"\bParquet\b", "par kay"),
    (r"\bparquet\b", "par kay"),
    (r"\bPostgreSQL\b", "post gres"),
    (r"\bPostgres\b", "post gres"),
    (r"\bMySQL\b", "my sequel"),
    (r"\bDuckDB\b", "duck D B"),
    (r"\bMongoDB\b", "mongo D B"),
    (r"\bDynamoDB\b", "dynamo D B"),
    (r"\bClickHouse\b", "click house"),
    (r"\bBigQuery\b", "big query"),
    (r"\bGraphQL\b", "graph Q L"),
    (r"\bFastAPI\b", "fast A P I"),
    (r"\bNginx\b", "engine X"),
    (r"\bNGINX\b", "engine X"),
    (r"\bkubectl\b", "kube control"),
    (r"\bK8s\b", "kubernetes"),
    (r"\bk8s\b", "kubernetes"),
    (r"\bPyTorch\b", "pie torch"),
    (r"\bNumPy\b", "num pie"),
    (r"\bSciPy\b", "sigh pie"),
    (r"\bDebezium\b", "deh bee zee um"),
    (r"\bHudi\b", "hoo dee"),
    (r"\bAthena\b", "a thee na"),
    (r"\bKinesis\b", "ki nee sis"),
    (r"\bGrafana\b", "gra fana"),
    (r"\bPrometheus\b", "pro me thee us"),
    (r"\bDatabricks\b", "data bricks"),
    (r"\bAirflow\b", "air flow"),
    (r"\bSnowpipe\b", "snow pipe"),
    (r"\bRedshift\b", "red shift"),
    (r"\bTerraform\b", "terra form"),
    (r"\bAnsible\b", "ansi bul"),
    (r"\bRedis\b", "red iss"),
    (r"\bSaaS\b", "sass"),
    (r"\bPaaS\b", "pass"),
    (r"\bIaaS\b", "I as a service"),
    (r"\bDevOps\b", "dev ops"),
    (r"\bMLOps\b", "M L ops"),
    (r"\bDataOps\b", "data ops"),
    (r"\bFinOps\b", "fin ops"),
    (r"\bGenAI\b", "gen A I"),
    (r"\bAQE\b", "A Q E"),
    (r"\bRDDs?\b", "R D D"),
    (r"\bSparkSQL\b", "spark sequel"),
    (r"\bNaN\b", "not a number"),
    (r"\bUTF-?8\b", "U T F 8"),
    (r"\bRegex\b", "rej ex"),
    (r"\bSSH\b", "S S H"),
    (r"\bSFTP\b", "S F T P"),
    (r"\bALB\b", "A L B"),
    (r"\bNLB\b", "N L B"),
    (r"\bSQS\b", "S Q S"),
    (r"\bSNS\b", "S N S"),
    (r"\bRDS\b", "R D S"),
    (r"\bSQLite\b", "sequel lite"),
    (r"\bNoSQL\b", "no sequel"),
    (r"\bNULL\b", "null"),
    (r"\bpay-per-use\b", "pay per use"),
    (r"\blagate hi\b", "lagate hee"),
    (r"\blagate hain\b", "lagate hai"),
    (r"\bARPU\b", "arpu"),
    (r"\bLTV\b", "L T V"),
    (r"\bCAC\b", "C A C"),
    (r"\bROI\b", "R O I"),
    (r"\bNPS\b", "N P S"),
    (r"\bDAU\b", "D A U"),
    (r"\bMAU\b", "M A U"),
    (r"\bWoW\b", "week over week"),
    (r"\bCTR\b", "C T R"),
    (r"\bCVR\b", "conversion rate"),
    (r"\bAOV\b", "average order value"),
    # Python Ecosystem
    (r"\bGIL\b", "G I L"),
    (r"\bPEP8\b", "pep 8"),
    (r"\bPyPI\b", "pie P I"),
    (r"\bFastAPI\b", "fast A P I"),
    (r"\bAsyncIO\b", "async I O"),
    (r"\bNumPy\b", "num pie"),
    (r"\bSciPy\b", "sigh pie"),
    (r"\bPandas\b", "pandas"),
    (r"\bPolars\b", "polars"),
    (r"\bDuckDB\b", "duck D B"),
    # AWS & Cloud Services
    (r"\bSQS\b", "S Q S"),
    (r"\bSNS\b", "S N S"),
    (r"\bSES\b", "S E S"),
    (r"\bRDS\b", "R D S"),
    (r"\bEBS\b", "E B S"),
    (r"\bEFS\b", "E F S"),
    (r"\bALB\b", "A L B"),
    (r"\bNLB\b", "N L B"),
    (r"\bWAF\b", "waf"),
    (r"\bAZs\b", "availability zones"),
    (r"\bAZ\b", "availability zone"),
    (r"\bRPO\b", "R P O"),
    (r"\bRTO\b", "R T O"),
    (r"\bDR\b", "disaster recovery"),
    (r"\bHA\b", "high availability"),
    # Security & Networking Protocols
    (r"\bmTLS\b", "mutual T L S"),
    (r"\bDDoS\b", "D doss"),
    (r"\bSAML\b", "sammel"),
    (r"\bOIDC\b", "O I D C"),
    (r"\bACL\b", "A C L"),
    (r"\bNACLs\b", "network A C Ls"),
    (r"\bNACL\b", "network A C L"),
    (r"\bBGP\b", "B G P"),
    (r"\bTCP\b", "T C P"),
    (r"\bUDP\b", "U D P"),
    (r"\bSSH\b", "S S H"),
    (r"\bSFTP\b", "S F T P"),
    (r"\bSMTP\b", "S M T P"),
    (r"\bPCI-DSS\b", "P C I D S S"),
    (r"\bISO27001\b", "I S O 27001"),
    # Banking & Compliance Extras
    (r"\bIFSC\b", "I F S C"),
    (r"\bMICR\b", "miker"),
    (r"\bPAN\b", "P A N"),
    (r"\bGST\b", "G S T"),
    (r"\bTDS\b", "T D S"),
    (r"\bEMI\b", "E M I"),
    (r"\bNPA\b", "N P A"),
    # SRE & Observability
    (r"\bSLO\b", "S L O"),
    (r"\bSLI\b", "S L I"),
    (r"\bMTTR\b", "M T T R"),
    (r"\bRCA\b", "root cause analysis"),
    # ML, AI, Infra & Modern Data Stack Extras
    (r"\bPyTorch\b", "pie torch"),
    (r"\bTensorFlow\b", "tensor flow"),
    (r"\bCUDA\b", "kuda"),
    (r"\bTPU\b", "T P U"),
    (r"\bLoRA\b", "lora"),
    (r"\bRLHF\b", "R L H F"),
    (r"\bvLLM\b", "V L L M"),
    (r"\bIaC\b", "infrastructure as code"),
    (r"\bK8s\b", "kubernetes"),
    (r"\bCFN\b", "cloud formation"),
    (r"\bArgoCD\b", "argo C D"),
    (r"\bOTel\b", "O tell"),
    (r"\bPromQL\b", "prom Q L"),
    (r"\bPOSIX\b", "posix"),
    (r"\bUTF-8\b", "U T F 8"),
    (r"\bISO8601\b", "I S O 8601"),
    (r"\bUTC\b", "U T C"),
    (r"\bIST\b", "I S T"),
    (r"\bBLOB\b", "blob"),
    (r"\bCLOB\b", "clob"),
    (r"\bCRUD\b", "crud"),
    (r"\bCQRS\b", "C Q R S"),
    (r"\bDLT\b", "D L T"),
    (r"\bADF\b", "A D F"),
    (r"\bBQ\b", "big query"),
    (r"\bGCS\b", "G C S"),
    (r"\bSCIM\b", "scim"),
    (r"\bCSRF\b", "C S R F"),
    (r"\bXSS\b", "X S S"),
    (r"\bSQLi\b", "sequel injection"),
    (r"\bCVE\b", "C V E"),
    (r"\bOWASP\b", "oh wasp"),
    (r"\bJWTs\b", "J W Ts"),
    (r"\bSnowpipe\b", "snow pipe"),
    (r"\bBackfill\b", "back fill"),
    (r"\b1NF\b", "first normal form"),
    (r"\b2NF\b", "second normal form"),
    (r"\b3NF\b", "third normal form"),
    (r"\b0-copy\b", "zero copy"),
    (r"\b401\b", "four oh one"),
    (r"\b403\b", "four oh three"),
    (r"\b429\b", "four twenty nine"),
    (r"\b500\b", "five hundred"),
    (r"\b200\b", "two hundred"),
    (r"\b404\b", "four oh four"),
    (r"\b502\b", "five oh two"),
    (r"\b503\b", "five oh three"),
    (r"\bREST\b", "rest"),
    (r"\bGraphQL\b", "graph Q L"),
    (r"\bKafka\b", "kafka"),
    # Fix Hindi homograph collisions (DE -> "दे", etc.) for hi-IN-MadhurNeural
    (r"\bDE\b", "D E"),
    (r"\bDEs\b", "D Es"),
    (r"\bVS\b", "versus"),
    (r"\bvs_comparison\b", ""),
    (r"\bmcq_quiz\b", ""),
    (r"\bfill_in_blank\b", ""),
    (r"\bmatch_the_pairs\b", ""),
    (r"\bodd_one_out\b", ""),
    # Verified Unique Data, Cloud, AI, Security, Networking & Finance Batch
    (r"\bCAP\b", "cap theorem"),
    (r"\bBASE\b", "base"),
    (r"\bHTAP\b", "H T A P"),
    (r"\bSPIFFE\b", "spiffy"),
    (r"\bPAM\b", "P A M"),
    (r"\bSIEM\b", "seem"),
    (r"\bSOAR\b", "soar"),
    (r"\bDPDP\b", "D P D P"),
    (r"\bSWIFT\b", "swift"),
    (r"\bCVV\b", "C V V"),
    (r"\bCAGR\b", "cager"),
    (r"\bMSK\b", "M S K"),
    (r"\bOSPF\b", "O S P F"),
    (r"\bVLAN\b", "V lan"),
    (r"\bFQDN\b", "F Q D N"),
    (r"\bARP\b", "arp"),
    (r"\bNAT\b", "nat"),
    (r"\bMTU\b", "M T U"),
    (r"\bQUIC\b", "quick"),
    (r"\bIMAP\b", "I map"),
    (r"\bPKCS\b", "P K C S"),
    (r"\bHSM\b", "H S M"),
    (r"\bHMAC\b", "H mac"),
    (r"\bECDSA\b", "E C D S A"),
    (r"\bAES-256\b", "A E S two fifty six"),
    (r"\bSHA-256\b", "sha two fifty six"),
    (r"\bRSA\b", "R S A"),
    (r"\bDLP\b", "D L P"),
    (r"\bCASB\b", "cas B"),
    (r"\bEDR\b", "E D R"),
    (r"\bXDR\b", "X D R"),
    (r"\bSARIF\b", "sariff"),
    (r"\bSBOM\b", "S bomb"),
    (r"\bHNSW\b", "H N S W"),
    (r"\bBM25\b", "B M twenty five"),
    (r"\bBERT\b", "bert"),
    (r"\bGPT\b", "G P T"),
    (r"\bONNX\b", "onyx"),
    (r"\bTRITON\b", "triton"),
    (r"\bFAISS\b", "face"),
    (r"\bPEFT\b", "peft"),
    (r"\bQLoRA\b", "Q lora"),
    (r"\bDPO\b", "D P O"),
    (r"\bPPO\b", "P P O"),
    (r"\bSFT\b", "S F T"),
    (r"\bROAS\b", "row ass"),
    (r"\bEBITDA\b", "ee bit dah"),
    (r"\bMRR\b", "M R R"),
    (r"\bARR\b", "A R R"),
    (r"\bRFM\b", "R F M"),
    (r"\bSQLite\b", "sequel lite"),
    (r"\bClickHouse\b", "click house"),
    (r"\bTrino\b", "tree no"),
    (r"\bPresto\b", "presto"),
    (r"\bMinIO\b", "min I O"),
    (r"\bMilvus\b", "milvus"),
    (r"\bWeaviate\b", "weave ee ate"),
    (r"\bQdrant\b", "quadrant"),
    (r"\bPinecone\b", "pine cone"),
    (r"\bChromaDB\b", "chroma D B"),
    (r"\bOllama\b", "oh lama"),
    (r"\bWandB\b", "weights and biases"),
    (r"\bLangGraph\b", "lang graph"),
    (r"\bCrewAI\b", "crew A I"),
    (r"\bOpenAI\b", "open A I"),
    # System Design, Networking, Python, Banking & Data Modeling Batch (+48)
]


def _normalize_for_speech(text: str, voice: str = "hi-IN-MadhurNeural") -> str:
    """Universal technical + Hinglish speech normalizer for natural human TTS.

    Handles currencies, storage/time units, throughput metrics, file extensions,
    URIs, snake_case & camelCase identifiers, versions, 100+ acronyms, and pauses.
    Original text stays untouched for Karaoke & SRT display.
    """
    is_hi = voice.lower().startswith("hi-")
    s = text

    # Brand name phonetic lock so TTS always says crisp "Mangesh Data A I" (never "mango"!)
    s = re.sub(r"@?\bMangesh\s*Data\s*AI\b", "मंगेश Data A I", s, flags=re.IGNORECASE)

    # 0. STRIP ALL EMOJIS & NON-SPEECH SYMBOLS so TTS NEVER says "rocket", "fire", "warning", etc.!
    s = re.sub(r"(\d+)\s*×", r"\1 times", s)
    s = re.sub(r"(\d+)\s*x\b", r"\1 times", s)
    s = s.replace("→", " to ").replace("⇒", " to ").replace("←", " ").replace("↑", " ").replace("↓", " ")
    s = s.replace("✓", " ").replace("✔", " ").replace("✕", " ").replace("✖", " ").replace("•", " ")
    s = s.replace("—", ", ").replace("–", ", ")
    # Remove Unicode emoji blocks, pictographs, dingbats, variation selectors, ZWJ
    s = re.sub(
        r"[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002300-\U000023FF\U0000FE00-\U0000FE0F\U0000200D\U00002B00-\U00002BFF]+",
        " ",
        s,
    )
    s = re.sub(r"\s{2,}", " ", s).strip()

    # 1. File URIs & extensions (e.g. s3://lake/a.parquet -> S 3 lake a dot parquet)
    s = re.sub(r"\bs3://([^\s]+)", lambda m: "S 3 " + m.group(1).replace("/", " "), s, flags=re.IGNORECASE)
    s = re.sub(r"\bgcs://([^\s]+)", lambda m: "G C S " + m.group(1).replace("/", " "), s, flags=re.IGNORECASE)
    s = re.sub(r"\bhttps?://", "", s, flags=re.IGNORECASE)
    for ext, spoken_ext in [
        ("parquet", "parquet"), ("sql", "sequel"), ("py", "python"),
        ("json", "jason"), ("csv", "C S V"), ("yaml", "yammel"), ("yml", "yammel"),
    ]:
        s = re.sub(rf"(?<=\w)\.{ext}\b", f" dot {spoken_ext}", s, flags=re.IGNORECASE)

    # 2. Version numbers (v2.0 -> version 2 point 0)
    s = re.sub(r"\bv(\d+)\.(\d+)\b", r"version \1 point \2", s)

    # 3. Currency (Indian + USD phrasing)
    s = re.sub(
        r"₹\s*(\d+(?:\.\d+)?)\s*Cr\b",
        lambda m: f"{m.group(1)} crore rupaye" if is_hi else f"{m.group(1)} crore rupees",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"₹\s*(\d+(?:\.\d+)?)\s*L\b",
        lambda m: f"{m.group(1)} lakh rupaye" if is_hi else f"{m.group(1)} lakh rupees",
        s,
    )
    s = re.sub(
        r"₹\s*(\d+(?:\.\d+)?)\s*[Kk]\b",
        lambda m: f"{m.group(1)} hazaar rupaye" if is_hi else f"{m.group(1)} thousand rupees",
        s,
    )
    s = re.sub(
        r"₹\s*([\d,]+(?:\.\d+)?)",
        lambda m: f"{m.group(1).replace(',', '')} rupaye" if is_hi else f"{m.group(1).replace(',', '')} rupees",
        s,
    )
    s = re.sub(r"\$\s*(\d+(?:\.\d+)?)\s*[Mm]\b", r"\1 million dollars", s)
    s = re.sub(r"\$\s*(\d+(?:\.\d+)?)\s*[Kk]\b", r"\1 thousand dollars", s)
    s = re.sub(r"\$\s*([\d,]+(?:\.\d+)?)", lambda m: f"{m.group(1).replace(',', '')} dollars", s)

    # 4. Technical units & throughput
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*[Mm]/s\b", r"\1 million per second", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*[Kk]/s\b", r"\1 thousand per second", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*ms\b", r"\1 millisecond", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*TB\b", r"\1 T B", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*GB\b", r"\1 G B", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*MB\b", r"\1 M B", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*KB\b", r"\1 K B", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s*[x×]\b", r"\1 times", s)
    s = re.sub(r"\b(\d+(?:\.\d+)?)%", r"\1 percent", s)
    s = re.sub(r"\bp99\b", "P 99", s, flags=re.IGNORECASE)
    s = re.sub(r"\b24/7\b", "24 by 7", s)

    # 5. Domain acronym & phrase dictionary
    for pat, repl in _TECH_PHRASE_MAP:
        s = re.sub(pat, repl, s)

    # 6. Auto-split unseen snake_case & camelCase identifiers naturally
    s = re.sub(r"(?<=\w)_(?=\w)", " ", s)
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)

    # 7. Operators, breath pauses & emoji cleanup
    s = s.replace("—", ", ").replace("–", ", ").replace("•", ", ").replace("|", ", ")
    s = s.replace("→", " se " if is_hi else " to ").replace("⇒", " to ")
    s = s.replace("==", " equals ").replace("!=", " not equal ").replace("≠", " not equal ")
    s = s.replace("<=", " less than or equal ").replace(">=", " greater than or equal ")
    s = s.replace("≤", " less than or equal ").replace("≥", " greater than or equal ")
    s = re.sub(r"[✓✔✕✖✗🚨⚡🔒🛡️🔑⚖️🏦📱🧊🔺📄🔍💻🧪🎯🧠🔧✨🛑🔥❄️🌳🔎🔀🐢]+", " ", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"([a-zA-Z0-9])/([a-zA-Z0-9])", r"\1 or \2", s)
    s = re.sub(r"\s+,\s+", ", ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def _remap_timings_to_display_words(
    display_text: str,
    spoken_timings: list[dict[str, Any]],
    total_duration: float,
) -> list[dict[str, Any]]:
    """Keep crisp original display tokens on Karaoke while anchored to exact TTS timings."""
    disp_words = [w for w in display_text.split() if w.strip()]
    if not disp_words:
        return spoken_timings
    if not spoken_timings:
        step = total_duration / len(disp_words)
        return [
            {"word": w, "start": round(i * step, 3), "end": round((i + 1) * step, 3)}
            for i, w in enumerate(disp_words)
        ]

    n_disp = len(disp_words)
    n_spk = len(spoken_timings)
    remapped: list[dict[str, Any]] = []
    for i, dw in enumerate(disp_words):
        s_idx = min(n_spk - 1, int(round(i * (n_spk - 1) / max(1, n_disp - 1)))) if n_disp > 1 else 0
        e_idx = min(n_spk - 1, int(round((i + 1) * n_spk / n_disp)) - 1)
        e_idx = max(s_idx, e_idx)
        st = float(spoken_timings[s_idx]["start"])
        en = float(spoken_timings[e_idx]["end"])
        if remapped and st < remapped[-1]["start"]:
            st = remapped[-1]["end"]
        en = max(en, st + 0.08)
        remapped.append({"word": dw, "start": round(st, 3), "end": round(en, 3)})
    return remapped


def _speed_to_rate(speed: float) -> str:
    pct = round((float(speed) - 1.0) * 100)
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


async def _try_stream(text: str, voice: str, rate: str) -> tuple[bytes, list[dict[str, Any]]]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    word_timings: list[dict[str, Any]] = []
    audio_bytes = bytearray()

    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            start = chunk["offset"] / 10_000_000.0
            dur = chunk["duration"] / 10_000_000.0
            word_timings.append({
                "word": chunk["text"],
                "start": round(start, 3),
                "end": round(start + max(dur, 0.08), 3),
            })

    return bytes(audio_bytes), word_timings


async def generate_tts_async(
    text: str,
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
) -> dict[str, Any]:
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    rate = _speed_to_rate(speed)
    spoken_text = _normalize_for_speech(text, voice=voice)

    candidates = [voice]
    for fallback in ("hi-IN-SwaraNeural", "en-IN-PrabhatNeural"):
        if fallback not in candidates:
            candidates.append(fallback)

    audio_bytes = b""
    raw_timings: list[dict[str, Any]] = []
    used_voice = voice
    last_err: Exception | None = None

    for v in candidates:
        for attempt in range(2):
            try:
                audio_bytes, raw_timings = await _try_stream(spoken_text, v, rate)
                if audio_bytes:
                    used_voice = v
                    break
            except Exception as e:
                last_err = e
                await asyncio.sleep(0.4)
        if audio_bytes:
            break

    if not audio_bytes:
        raise RuntimeError(f"Edge-TTS failed across {candidates}: {last_err}")

    out_mp3.write_bytes(audio_bytes)

    words = [w for w in text.split() if w.strip()]
    if raw_timings:
        total_duration = max(raw_timings[-1]["end"] + 0.35, 1.0)
    else:
        total_duration = max(len(words) / (2.7 * max(speed, 0.5)), 2.5)
    word_timings = _remap_timings_to_display_words(text, raw_timings, total_duration)

    return {
        "audio_path": str(out_mp3),
        "voice": used_voice,
        "speed": speed,
        "duration": round(total_duration, 3),
        "spoken_text": spoken_text,
        "words": word_timings,
    }


def generate_tts(
    text: str,
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
) -> dict[str, Any]:
    return asyncio.run(generate_tts_async(text, out_mp3, voice, speed))


def _beat_prosody(idx: int, total: int, beat: dict[str, Any], base_speed: float) -> tuple[str, str]:
    """Return human-like (rate, pitch) per beat so voice NEVER sounds like a flat teleprompter."""
    eng = str(beat.get("engine", "")).lower()
    txt = f"{beat.get('label', '')} {beat.get('spoken_text', '')}".lower()
    rate_delta = 0
    pitch_hz = 0
    if idx == 0:
        # Punchy energetic Reels opening hook
        rate_delta = 12
        pitch_hz = 3
    elif idx == total - 1:
        # Warm crisp upbeat outro/CTA
        rate_delta = 10
        pitch_hz = 2
    elif any(k in txt for k in ("error", "crash", "oom", "fraud", "block", "danger", "lie", "trap", "wrong", "429", "breach", "never", "fail")) or any(k in eng for k in ("fraud", "alarm", "tripwire", "breach", "odd_one_out")):
        # Deliberate clear emphasis on problems/warnings
        rate_delta = 2
        pitch_hz = -2
    elif any(k in txt for k in ("fast", "10x", "12x", "instant", "safe", "zero", "match", "pass", "boom", "clean")):
        # Crisp confident lift on solutions/wins
        rate_delta = 9
        pitch_hz = 1
    else:
        # Keep normal explanation brisk & engaging (not slow teleprompter!)
        rate_delta = 6
    pct = max(-30, min(40, int(round((base_speed - 1.0) * 100)) + rate_delta))
    rate = f"+{pct}%" if pct >= 0 else f"{pct}%"
    pitch = f"+{pitch_hz}Hz" if pitch_hz >= 0 else f"{pitch_hz}Hz"
    return rate, pitch


def _probe_mp3_dur(mp3_path: Path) -> float:
    import subprocess
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp3_path)],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0 and r.stdout.strip():
            return float(r.stdout.strip())
    except Exception:
        pass
    return 0.0


async def _try_stream_prosody(text: str, voice: str, rate: str, pitch: str) -> tuple[bytes, list[dict[str, Any]]]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    word_timings: list[dict[str, Any]] = []
    audio_bytes = bytearray()
    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            start = chunk["offset"] / 10_000_000.0
            dur = chunk["duration"] / 10_000_000.0
            word_timings.append({
                "word": chunk["text"],
                "start": round(start, 3),
                "end": round(start + max(dur, 0.08), 3),
            })
    return bytes(audio_bytes), word_timings


def _beat_mentor_style(idx: int, total: int, beat: dict[str, Any]) -> str:
    """Return expressive human delivery style string for Gemini 3.8 TTS."""
    eng = str(beat.get("engine") or "").lower()
    if idx == 0 or "hook" in eng:
        return "energetic, curious, slightly teasing young Indian tech mentor speaking Hinglish, punchy Reels hook pace"
    if idx == total - 1 or "cta" in eng or "checklist" in eng:
        return "warm, reassuring, friendly senior developer wrapping up with upbeat confidence"
    return "confident, crisp, conversational Indian tech mentor explaining step by step with sharp emphasis on key terms"


_LAST_GEMINI_TTS_ERROR = ""


_STUDIO_EQ_FILTER = (
    "highpass=f=80,"
    "equalizer=f=180:width_type=o:width=1.2:g=2.5,"
    "equalizer=f=3400:width_type=o:width=1.5:g=3.0,"
    "acompressor=threshold=-18dB:ratio=3:attack=8:release=120:makeup=2,"
    "loudnorm=I=-15:TP=-1.5:LRA=9"
)


def _apply_studio_voice_eq(src_audio: Path, dst_mp3: Path, trim_silence: bool = True) -> bool:
    """Master raw TTS audio with warm podcast/Reels EQ + gentle compression + loudness norm."""
    import subprocess
    af_parts = []
    if trim_silence:
        af_parts.append("silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08,areverse")
    af_parts.append(_STUDIO_EQ_FILTER)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src_audio),
            "-af", ",".join(af_parts),
            "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000",
            str(dst_mp3),
        ],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    return dst_mp3.exists() and dst_mp3.stat().st_size >= 1000


_KEY_COOLDOWN: dict[str, float] = {}


def _is_key_cooling(tag: str) -> bool:
    import time
    return _KEY_COOLDOWN.get(tag, 0.0) > time.time()


def _cool_key(tag: str, code: int) -> None:
    import time
    if code in (401, 403):
        _KEY_COOLDOWN[tag] = time.time() + 3600.0  # 1h for bad/unauthorized key
    elif code in (402, 429, 503):
        _KEY_COOLDOWN[tag] = time.time() + 600.0   # 10m for quota/rate-limit


def _collect_env_key_pairs(prefix: str) -> list[tuple[str, str]]:
    """Collect (env_var_name, secret_value) pairs for base + numbered env keys, deduped."""
    import os
    from .tts_quota import list_configured_key_names
    return [(n, (os.getenv(n) or "").strip()) for n in list_configured_key_names(prefix) if (os.getenv(n) or "").strip()]


def _collect_env_keys(prefix: str) -> list[str]:
    """Collect base + all numbered env keys (e.g. PREFIX, PREFIX_1..12, PREFIX1..12), deduped."""
    return [v for _, v in _collect_env_key_pairs(prefix)]


_SARVAM_V3_LEGACY_MAP = {
    "abhilash": "shubh",
    "anushka": "priya",
    "manisha": "kavya",
    "vidya": "neha",
    "arya": "shreya",
    "karun": "aditya",
}


def _try_sarvam_tts(text: str, speaker: str = "shubh", pace: float = 1.05) -> bytes:
    """Synthesize natural Indian Hindi/Hinglish WAV via Sarvam AI Bulbul v3 with multi-key rotation & live quota tracking."""
    import base64
    import hashlib
    import httpx
    from .tts_quota import record_tts_call

    pairs = _collect_env_key_pairs("SARVAM_API_KEY")
    if not pairs or not text.strip():
        return b""
    sp = _SARVAM_V3_LEGACY_MAP.get((speaker or "").lower().strip(), (speaker or "shubh").lower().strip())
    for key_name, api_key in pairs:
        ktag = "sarvam:" + hashlib.md5(api_key.encode()).hexdigest()[:8]
        if _is_key_cooling(ktag):
            continue
        try:
            resp = httpx.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
                json={
                    "text": text[:2400],
                    "target_language_code": "hi-IN",
                    "speaker": sp,
                    "pace": max(0.7, min(1.5, float(pace))),
                    "speech_sample_rate": 24000,
                    "model": "bulbul:v3",
                },
                timeout=30.0,
            )
            if resp.status_code != 200:
                _cool_key(ktag, resp.status_code)
                record_tts_call("sarvam", key_name, resp.status_code, error_msg=f"HTTP {resp.status_code}")
                continue
            audios = (resp.json() or {}).get("audios") or []
            if audios and isinstance(audios[0], str):
                record_tts_call("sarvam", key_name, 200, chars=len(text[:2400]), voice_label=f"sarvam:{sp} ({key_name})")
                return base64.b64decode(audios[0])
        except Exception as e:
            record_tts_call("sarvam", key_name, 0, error_msg=type(e).__name__)
            continue
    return b""


def _try_elevenlabs_tts(text: str, voice_id: str = "") -> bytes:
    """Synthesize expressive Hindi/Hinglish MP3 via ElevenLabs Multilingual v2 with multi-key rotation & live quota tracking."""
    import hashlib
    import os
    import httpx
    from .tts_quota import record_tts_call

    pairs = _collect_env_key_pairs("ELEVENLABS_API_KEY")
    if not pairs or not text.strip():
        return b""
    vid = (voice_id or os.getenv("ELEVENLABS_VOICE_ID", "")).strip() or "pNInz6obpgDQGcFmaJgB"  # Adam
    for key_name, api_key in pairs:
        ktag = "eleven:" + hashlib.md5(api_key.encode()).hexdigest()[:8]
        if _is_key_cooling(ktag):
            continue
        try:
            resp = httpx.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
                headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
                json={
                    "text": text[:2400],
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {"stability": 0.42, "similarity_boost": 0.78, "style": 0.35, "use_speaker_boost": True},
                },
                timeout=30.0,
            )
            if resp.status_code == 200 and len(resp.content) > 500:
                record_tts_call("elevenlabs", key_name, 200, chars=len(text[:2400]), voice_label=f"elevenlabs ({key_name})")
                return resp.content
            _cool_key(ktag, resp.status_code)
            record_tts_call("elevenlabs", key_name, resp.status_code, error_msg=f"HTTP {resp.status_code}")
        except Exception as e:
            record_tts_call("elevenlabs", key_name, 0, error_msg=type(e).__name__)
            continue
    return b""


def _finish_single_pass_audio(
    raw_bytes: bytes,
    ext: str,
    tmp_dir: Path,
    out_mp3: Path,
    beats: list[dict[str, Any]],
    project: dict[str, Any],
    voice_label: str,
    mode_label: str,
) -> dict[str, Any]:
    """Master a single-pass cloud TTS clip with Studio EQ and distribute word timings evenly per beat."""
    import subprocess

    full_raw = tmp_dir / f"{mode_label}_raw.{ext}"
    full_raw.write_bytes(raw_bytes)
    if not _apply_studio_voice_eq(full_raw, out_mp3, trim_silence=False):
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(full_raw), "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000", str(out_mp3)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        )
    real_total = _probe_mp3_dur(out_mp3) or max(3.0, sum(len((b.get("spoken_text") or "").split()) for b in beats) / 2.6)
    total_words_all = sum(max(1, len((b.get("spoken_text") or "").split())) for b in beats)
    all_words: list[dict[str, Any]] = []
    c = 0.0
    for b in beats:
        disp_words = [w for w in (b.get("spoken_text") or "").split() if w.strip()]
        w_cnt = max(1, len(disp_words))
        b_dur = real_total * (w_cnt / max(1, total_words_all))
        b["start"] = round(c, 3)
        b["end"] = round(c + b_dur, 3)
        b["duration"] = round(b_dur, 3)
        step = b_dur / max(1, len(disp_words))
        for wi, dw in enumerate(disp_words):
            all_words.append({
                "word": dw,
                "start": round(c + wi * step, 3),
                "end": round(c + (wi + 1) * step, 3),
            })
        c += b_dur
    if beats:
        beats[-1]["end"] = round(real_total, 3)
        beats[-1]["duration"] = round(beats[-1]["end"] - beats[-1]["start"], 3)
    project["words"] = all_words
    project["target_duration"] = round(real_total, 3)
    project["_exact_beat_tts"] = True
    return {
        "voice": voice_label,
        "duration": round(real_total, 3),
        "words": all_words,
        "mode": mode_label,
    }


def _try_gemini_tts(text: str, style: str, voice_name: str = "Puck") -> bytes:
    """Synthesize expressive Hindi/Hinglish WAV via Gemini 3.8 Flash TTS with multi-key rotation & live quota tracking."""
    global _LAST_GEMINI_TTS_ERROR
    _LAST_GEMINI_TTS_ERROR = ""
    import base64
    import hashlib
    import httpx
    from .tts_quota import parse_gemini_retry_seconds, record_tts_call

    pairs = _collect_env_key_pairs("GEMINI_API_KEY")
    if not pairs or not text.strip():
        _LAST_GEMINI_TTS_ERROR = "GEMINI_API_KEY missing"
        return b""
    for key_name, api_key in pairs:
        ktag = "gemini:" + hashlib.md5(api_key.encode()).hexdigest()[:8]
        if _is_key_cooling(ktag):
            continue
        try:
            resp = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/interactions",
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json={
                    "model": "gemini-3.8-flash-tts",
                    "input": [{
                        "type": "user_input",
                        "content": [{
                            "type": "text",
                            "text": text,
                            "annotations": [{"type": "speech_metadata", "style": style}],
                        }],
                    }],
                    "response_format": {"type": "audio"},
                    "generation_config": {"speech_config": [{"voice": voice_name}]},
                },
                timeout=30.0,
            )
            if resp.status_code != 200:
                _cool_key(ktag, resp.status_code)
                retry_s = parse_gemini_retry_seconds(resp.text) if resp.status_code == 429 else 0.0
                record_tts_call("gemini", key_name, resp.status_code, retry_after_sec=retry_s, error_msg=f"HTTP {resp.status_code}")
                if resp.status_code == 429:
                    _LAST_GEMINI_TTS_ERROR = "HTTP 429 (free tier 10 req/day quota exhausted)"
                else:
                    _LAST_GEMINI_TTS_ERROR = f"HTTP {resp.status_code}"
                continue
            data = resp.json()
            for step in (data.get("steps") or []):
                for item in (step.get("content") or []):
                    if isinstance(item, dict) and item.get("data"):
                        record_tts_call("gemini", key_name, 200, chars=len(text), voice_label=f"gemini:{voice_name} ({key_name})")
                        return base64.b64decode(item["data"])
            out_audio = data.get("output_audio") or {}
            if out_audio.get("data"):
                record_tts_call("gemini", key_name, 200, chars=len(text), voice_label=f"gemini:{voice_name} ({key_name})")
                return base64.b64decode(out_audio["data"])
        except Exception as e:
            record_tts_call("gemini", key_name, 0, error_msg=type(e).__name__)
            continue
    return b""


def generate_expressive_beats_tts(
    project: dict[str, Any],
    out_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    speed: float = 1.0,
    pause_sec: float = 0.11,
) -> dict[str, Any]:
    """Synthesize EACH beat with natural human prosody (Gemini 3.8 TTS free tier -> Edge-TTS fallback)
    and concatenate with crisp Reels breath pauses.
    """
    import shutil
    import subprocess

    beats = project.get("beats") or []
    use_auto = voice.startswith("auto:")
    use_gemini = voice.startswith("gemini:")
    use_sarvam = voice.startswith("sarvam:")
    use_eleven = voice.startswith("elevenlabs:")
    gemini_voice = voice.split(":", 1)[1].strip() if use_gemini else "Puck"
    sarvam_speaker = voice.split(":", 1)[1].strip() if use_sarvam else "shubh"
    eleven_vid = voice.split(":", 1)[1].strip() if use_eleven else ""
    if eleven_vid == "default":
        eleven_vid = ""
    is_fem = sarvam_speaker in ("priya", "kavya", "neha", "ritu", "pooja", "simran", "ishita", "shreya", "anushka", "manisha", "vidya", "arya")
    edge_fallback_voice = (
        "hi-IN-SwaraNeural" if (use_sarvam and is_fem)
        else (voice if (not use_auto and not use_gemini and not use_sarvam and not use_eleven) else "hi-IN-MadhurNeural")
    )

    if not beats or shutil.which("ffmpeg") is None:
        return generate_tts(project.get("full_script", ""), out_mp3, voice=edge_fallback_voice, speed=speed)

    # Smart Manual Duration Mode pacing: gently adjust effective_speed so real audio lands near target_sec
    effective_speed = float(speed)
    if project.get("duration_mode") == "manual":
        target_sec = float(project.get("manual_target_sec") or 0)
        total_words = sum(len((b.get("spoken_text") or "").split()) for b in beats)
        if target_sec >= 15 and total_words >= 8:
            est_at_1x = total_words / 2.55 + len(beats) * pause_sec
            ratio = est_at_1x / max(target_sec, 10.0)
            effective_speed = max(0.82, min(1.32, ratio))

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_mp3.parent / "_tts_beats"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for old in tmp_dir.glob("*"):
        old.unlink(missing_ok=True)

    # Create natural silence breath pause mp3 once
    silence_mp3 = tmp_dir / "pause.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{pause_sec:.2f}", "-q:a", "4", str(silence_mp3)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )

    concat_files: list[Path] = []
    all_words: list[dict[str, Any]] = []
    cursor = 0.0
    used_voice = edge_fallback_voice

    # 1) SMART HINDI AUTO-ROUTING CHAIN (honors explicit choice first, then gracefully rotates across ALL providers!)
    clean_parts = [_normalize_for_speech((b.get("spoken_text") or "").strip(), voice=edge_fallback_voice) for b in beats if (b.get("spoken_text") or "").strip()]
    full_norm = "\n\n".join(clean_parts)
    full_plain = "\n\n".join(clean_parts)
    unified_style = (
        "authentic, warm, friendly young Indian tech mentor speaking natural conversational Hindi and Hinglish "
        "in one consistent voice throughout. Let the script itself drive mood, energy, subtle audible natural breaths, "
        "and organic pauses — curious and engaging on hooks, calm and clear during explanations, "
        "slightly punchy on key numbers and fixes, warm on the outro"
    )

    # Order providers based on selected voice (auto:hindi tries ALL cloud providers in best quality order!)
    if use_sarvam:
        route = ["sarvam", "gemini", "eleven"]
    elif use_eleven:
        route = ["eleven", "sarvam", "gemini"]
    elif use_gemini or use_auto:
        route = ["gemini", "sarvam", "eleven"]
    else:
        route = []

    for prov in route:
        if prov == "gemini":
            wav_bytes = _try_gemini_tts(full_norm, unified_style, gemini_voice)
            if wav_bytes:
                return _finish_single_pass_audio(wav_bytes, "wav", tmp_dir, out_mp3, beats, project, f"gemini:{gemini_voice}", "gemini_hindi_auto")
        elif prov == "sarvam":
            s_wav = _try_sarvam_tts(full_plain, speaker=sarvam_speaker, pace=max(0.95, min(1.25, effective_speed * 1.04)))
            if s_wav:
                res_s = _finish_single_pass_audio(s_wav, "wav", tmp_dir, out_mp3, beats, project, f"sarvam:{sarvam_speaker}", "sarvam_bulbul_v3_hindi")
                res_s["gemini_fallback_reason"] = _LAST_GEMINI_TTS_ERROR if (use_gemini or use_auto) else ""
                return res_s
        elif prov == "eleven":
            el_mp3 = _try_elevenlabs_tts(full_plain, voice_id=eleven_vid)
            if el_mp3:
                res_e = _finish_single_pass_audio(el_mp3, "mp3", tmp_dir, out_mp3, beats, project, f"elevenlabs:{eleven_vid or 'adam'}", "elevenlabs_hindi_multilingual")
                res_e["gemini_fallback_reason"] = _LAST_GEMINI_TTS_ERROR if (use_gemini or use_auto) else ""
                return res_e

    # 2) ALL-OR-NOTHING Edge-TTS fallback (locks ONE single consistent voice across ALL beats — NEVER mixes male/female!)
    locked_edge_voice = edge_fallback_voice

    async def _synth_all():
        nonlocal used_voice, locked_edge_voice
        results = []
        for idx, b in enumerate(beats):
            raw_text = (b.get("spoken_text") or "").strip()
            if not raw_text:
                results.append((b"", [], "", "mp3"))
                continue
            norm_text = _normalize_for_speech(raw_text, voice=locked_edge_voice)
            rate, pitch = _beat_prosody(idx, len(beats), b, effective_speed)
            audio_b = b""
            timings: list[dict[str, Any]] = []
            # Retry the SAME locked voice 3 times first — NEVER switch Madhur -> Swara mid-reel!
            for attempt in range(3):
                try:
                    audio_b, timings = await _try_stream_prosody(norm_text, locked_edge_voice, rate, pitch)
                    if audio_b:
                        used_voice = locked_edge_voice
                        break
                except Exception:
                    await asyncio.sleep(0.45 * (attempt + 1))
            if not audio_b:
                # Last-resort same-gender fallback (only if locked voice is completely unavailable)
                alt_voices = ("en-IN-PrabhatNeural",) if "Swara" not in locked_edge_voice and "Neerja" not in locked_edge_voice else ("en-IN-NeerjaNeural",)
                for v in alt_voices:
                    try:
                        audio_b, timings = await _try_stream_prosody(norm_text, v, rate, pitch)
                        if audio_b:
                            used_voice = v
                            locked_edge_voice = v
                            break
                    except Exception:
                        await asyncio.sleep(0.4)
            results.append((audio_b, timings, raw_text, "mp3"))
        return results

    beat_results = asyncio.run(_synth_all())

    for idx, (b, (audio_b, raw_timings, raw_text, ext)) in enumerate(zip(beats, beat_results)):
        b_mp3 = tmp_dir / f"beat_{idx:02d}.mp3"
        b_raw = tmp_dir / f"beat_{idx:02d}_raw.{ext}"
        if audio_b:
            b_raw.write_bytes(audio_b)
            # Trim built-in leading/trailing dead silence for crisp Reels pacing!
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(b_raw),
                    "-af", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,areverse",
                    "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000",
                    str(b_mp3),
                ],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            if not b_mp3.exists() or b_mp3.stat().st_size < 500:
                if ext == "mp3":
                    b_mp3.write_bytes(audio_b)
                else:
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", str(b_raw), "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000", str(b_mp3)],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
            dur = _probe_mp3_dur(b_mp3)
            if dur <= 0.1:
                dur = max(1.0, (raw_timings[-1]["end"] + 0.15) if raw_timings else len(raw_text.split()) / 2.5)
        else:
            dur = max(1.5, len(raw_text.split()) / 2.5)
            b_mp3 = silence_mp3

        b_start = round(cursor, 3)
        gap = pause_sec if idx < len(beats) - 1 else 0.45
        b_end = round(cursor + dur + gap, 3)
        b["start"] = b_start
        b["end"] = b_end
        b["duration"] = round(b_end - b_start, 3)

        # Remap display words with EXACT offset inside this beat (even-spaced fallback if Edge-TTS omits WordBoundary)
        disp_words = [w for w in raw_text.split() if w.strip()]
        if disp_words:
            if raw_timings:
                remapped = _remap_timings_to_display_words(disp_words, raw_timings, dur)
            else:
                step = dur / len(disp_words)
                remapped = [
                    {"word": w, "start": round(i * step, 3), "end": round((i + 1) * step, 3)}
                    for i, w in enumerate(disp_words)
                ]
            for wt in remapped:
                all_words.append({
                    "word": wt["word"],
                    "start": round(b_start + float(wt["start"]), 3),
                    "end": round(b_start + float(wt["end"]), 3),
                })

        concat_files.append(b_mp3)
        if idx < len(beats) - 1:
            concat_files.append(silence_mp3)
        cursor = b_end

    # Trailing breathing room so last word NEVER cuts off
    concat_files.append(silence_mp3)
    list_txt = tmp_dir / "concat.txt"
    list_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in concat_files), encoding="utf-8")
    # Apply Warm Studio EQ + Compressor + Loudness Mastering to the concatenated Edge-TTS clip!
    raw_concat = tmp_dir / "concat_raw.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000", str(raw_concat)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    if not _apply_studio_voice_eq(raw_concat, out_mp3, trim_silence=False):
        out_mp3.write_bytes(raw_concat.read_bytes())
    real_total = _probe_mp3_dur(out_mp3) or cursor
    final_total = round(max(real_total, cursor), 3)
    if beats:
        beats[-1]["end"] = final_total
        beats[-1]["duration"] = round(beats[-1]["end"] - beats[-1]["start"], 3)

    project["words"] = all_words
    project["target_duration"] = final_total
    project["_exact_beat_tts"] = True
    return {
        "voice": used_voice,
        "duration": final_total,
        "words": all_words,
        "mode": "edge_studio_eq_locked",
        "gemini_fallback_reason": _LAST_GEMINI_TTS_ERROR if use_gemini else "",
    }


def align_beats_to_words(project: dict[str, Any]) -> dict[str, Any]:
    """Align every beat's start/end/duration to the EXACT Edge-TTS WordBoundary timestamps.

    Fixes audio-visual drift caused by proportional duration scaling.
    Contiguous beats guarantee zero gaps and beat-accurate transition whoosh SFX.
    """
    beats = project.get("beats") or []
    words = project.get("words") or []
    if not beats or not words:
        return project

    counts = [max(1, len([w for w in (b.get("spoken_text") or "").split() if w.strip()])) for b in beats]
    total_text_words = sum(counts)
    total_tts_words = len(words)
    total_dur = max(float(project.get("target_duration") or 0), float(words[-1].get("end", 0)) + 0.25)

    # Map cumulative beat word counts proportionally onto Edge-TTS word indices
    # (exact 1:1 when counts match, smooth fallback if TTS splits/merges tokens)
    cum = 0
    boundaries: list[float] = [0.0]
    for i, c in enumerate(counts[:-1]):
        cum += c
        if total_text_words == total_tts_words:
            idx = min(cum, total_tts_words - 1)
        else:
            idx = min(max(1, int(round(cum * total_tts_words / max(1, total_text_words)))), total_tts_words - 1)
        # Switch visual right at the start of the NEXT beat's first spoken word
        next_start = float(words[idx].get("start", boundaries[-1] + 0.5))
        prev_end = float(words[max(0, idx - 1)].get("end", next_start))
        # Midpoint inside the natural pause between sentences (ultra-crisp on beat!)
        cut = round((prev_end + next_start) / 2.0, 3) if next_start >= prev_end else round(next_start, 3)
        boundaries.append(max(boundaries[-1] + 0.4, min(cut, total_dur - 0.4)))
    boundaries.append(round(total_dur, 3))

    for i, b in enumerate(beats):
        b["start"] = round(boundaries[i], 2)
        b["end"] = round(boundaries[i + 1], 2)
        b["duration"] = round(max(0.4, b["end"] - b["start"]), 2)

    project["target_duration"] = round(total_dur, 2)
    return project
