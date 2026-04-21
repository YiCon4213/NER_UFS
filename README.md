**Project Description**

This project is a framework for optimizing urban flood-prone areas and flood hotspots based on text data crawled from Weibo social media. It uses a BERT-BiLSTM-CRF NER model to identify the location information of flood disasters in text data and converts it into flood sample points. The samples are then used to train a machine learning model.

**project structure**

NER_UFS/
│
├── data/                  # Data folder
│   ├── raw_data/          # Social media data scraping and Weibo annotation data
│   └── README.md          #Remote sensing data sources and data processing methods，And other data to support this conclusion
│
├── models/                # Main model script
│   └── external/ 

│   	└── .gitkeep 

├── utils/                 # Tool scripts (data processing and plotting)
│
└── README.md              # Introduction to the Warehouse Project



**external**

Please download the BERT-BiLSTM-CRF model code from the link https://github.com/lijinchang-shazhu/bert_bilstm_crf_ner_pytorch-master.git and place it in the `models/external/` folder.

Please download the weibo-search model code from the link https://github.com/dataabc/weibo-search.git and place it in the `models/external/` folder.



**Acknowledgements**

Thank you for LI Jinchang's provision of the bert_bilstm_crf_ner_pytorch-master The basic code library. 
Thank Chen Lei for providing the weibo-search basic code library.
