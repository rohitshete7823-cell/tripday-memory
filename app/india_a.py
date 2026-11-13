"""All-India sample catalogue, part A. Format: state -> "City|climate zone" -> rows of
Name|kind|lat|lng|popularity[|cN]  (cN = closed weekday, Mon=0). SAMPLE data: verify before launch."""
DATA = {
"Andhra Pradesh": {
"Visakhapatnam|EP": """
RK Beach|beach|17.7142|83.3237|85
Kailasagiri Hill Park|sunset|17.7490|83.3420|82
INS Kursura Submarine Museum|museum|17.7175|83.3295|80
Simhachalam Temple|temple|17.7665|83.2506|84
Rushikonda Beach|beach|17.7820|83.3850|80
Yarada Beach|beach|17.6560|83.2700|62""",
"Tirupati|EC": """
Tirumala Venkateswara Temple|temple|13.6833|79.3474|98
Sri Padmavathi Ammavari Temple|temple|13.6080|79.4500|80
Kapila Theertham|falls|13.6540|79.4210|72
Sri Govindaraja Swamy Temple|etemple|13.6300|79.4190|74
Chandragiri Fort|fort|13.5830|79.3170|68
Silathoranam Rock Arch|view|13.6870|79.3400|60""",
"Vijayawada|EP": """
Kanaka Durga Temple|temple|16.5150|80.6060|90
Undavalli Caves|caves|16.4960|80.5810|78
Prakasam Barrage|sunset|16.5060|80.6050|75
Bhavani Island|island|16.5230|80.5800|70
Amaravati Stupa|stupa|16.5750|80.3580|68
Kondapalli Fort|fort|16.6250|80.5300|62""",
"Araku Valley|SH": """
Borra Caves|caves|18.2810|83.0390|90
Araku Tribal Museum|museum|18.3270|82.8760|72
Padmapuram Gardens|garden|18.3330|82.8700|68
Chaparai Waterfalls|falls|18.2900|82.8000|70
Galikonda View Point|view|18.2700|82.9900|64
Araku Coffee Museum|tea|18.3275|82.8770|62""",
"Srisailam|DC": """
Mallikarjuna Jyotirlinga Temple|temple|16.0740|78.8680|92
Srisailam Dam|lake|16.0860|78.8970|78
Pathala Ganga Ropeway|ride|16.0780|78.8770|72
Akka Mahadevi Caves|caves|16.1500|78.8300|62
Sakshi Ganapati Temple|temple|16.0660|78.8500|60""",
},
"Arunachal Pradesh": {
"Tawang|HA": """
Tawang Monastery|monastery|27.5860|91.8570|95
Sela Pass|pass|27.5040|92.1040|88
Tawang War Memorial|memorial|27.5900|91.8690|75
Sangetsar Lake|lake|27.7200|91.8300|78
Nuranang Falls|falls|27.5560|91.9870|76""",
"Ziro|NE": """
Hong Village and Ziro rice fields|village|27.5450|93.8300|85
Talley Valley Wildlife Sanctuary|hill|27.5500|93.9000|70
Kile Pakho Ridge|view|27.6000|93.8300|65
Meghna Cave Temple|temple|27.5300|93.8100|60
Tarin Fish Farm|lake|27.5900|93.8350|55""",
"Itanagar|NE": """
Ganga Lake|lake|27.0700|93.5800|78
Itanagar Gompa|monastery|27.0900|93.6200|72
Ita Fort|fort|27.0930|93.6310|70
Jawaharlal Nehru State Museum|museum|27.0880|93.6130|68
Indira Gandhi Park, Itanagar|garden|27.1000|93.6220|55""",
"Bomdila and Dirang|HH": """
Bomdila Monastery|monastery|27.2650|92.4240|80
Sangti Valley|valley|27.4000|92.2700|74
Dirang Dzong|town|27.3580|92.2400|72
Bomdila View Point|view|27.2700|92.4100|70
Eaglenest Wildlife Sanctuary|park|27.1000|92.4000|60""",
},
"Assam": {
"Guwahati|NE": """
Kamakhya Temple|temple|26.1664|91.7056|95
Umananda Island Temple|island|26.1960|91.7450|78
Brahmaputra sunset cruise|sunset|26.1870|91.7400|80
Assam State Museum|museum|26.1850|91.7510|68
Fancy Bazaar|market|26.1830|91.7400|66
Pobitora Wildlife Sanctuary|park|26.2200|92.0500|72""",
"Kaziranga|NE": """
Kaziranga Central Range safari (Kohora)|park|26.5830|93.4100|97
Kaziranga Western Range safari (Bagori)|park|26.5770|93.2700|88
Kaziranga National Orchid Park|garden|26.5800|93.4200|72
Hathikuli Tea Estate|tea|26.5700|93.4500|65
Kakochang Waterfall|falls|26.5200|93.5500|60""",
"Majuli|NE": """
Kamalabari Satra|monastery|26.9500|94.1700|85
Auniati Satra|monastery|26.9300|94.1000|82
Samaguri Satra mask makers|village|26.9700|94.2300|78
Dakhinpat Satra|monastery|26.9000|94.2400|70
Majuli riverside sunset|sunset|26.9200|94.1500|66""",
"Sivasagar|NE": """
Rang Ghar|monument|26.9640|94.6170|85
Talatal Ghar|palace|26.9660|94.6200|82
Sivadol Temple|temple|26.9870|94.6370|80
Kareng Ghar, Garhgaon|palace|26.9360|94.7430|70
Charaideo Maidams|monument|26.9400|94.8800|74""",
"Jorhat|NE": """
Tocklai Tea Research Institute|tea|26.7500|94.2200|70
Hoollongapar Gibbon Sanctuary|park|26.6800|94.3500|80
Jorhat Gymkhana Club|town|26.7500|94.2000|58
Dhekiakhowa Bornamghar|temple|26.7900|94.3500|66
Nimati Ghat|ghat|26.8600|94.2400|62""",
},
"Bihar": {
"Patna|NP": """
Golghar|monument|25.6200|85.1390|75
Takht Sri Patna Sahib|gurudwara|25.5960|85.2300|88
Bihar Museum|museum|25.6080|85.1100|82
Buddha Smriti Park|garden|25.6050|85.1380|68
Gandhi Ghat Ganga aarti|ghat|25.6220|85.1700|70""",
"Bodh Gaya|NP": """
Mahabodhi Temple|temple|24.6959|84.9911|98
Great Buddha Statue|monument|24.6920|84.9870|85
Thai Monastery, Bodh Gaya|monastery|24.6930|84.9880|72
Sujata Stupa|stupa|24.6970|85.0050|65
Dungeshwari Cave Temples|caves|24.7700|85.0500|60""",
"Rajgir|NP": """
Vishwa Shanti Stupa ropeway|ride|25.0020|85.4460|85
Griddhakuta (Vulture Peak)|hill|25.0010|85.4470|72
Rajgir Glass Bridge and Nature Safari|park|24.9900|85.4300|80
Rajgir Hot Springs|temple|25.0170|85.4200|68
Venu Vana|garden|25.0200|85.4180|58""",
"Nalanda|NP": """
Nalanda University ruins|monument|25.1360|85.4440|92
Nalanda Archaeological Museum|museum|25.1370|85.4470|72|c4
Xuanzang Memorial Hall|memorial|25.1250|85.4500|62
Pawapuri Jal Mandir|temple|25.0880|85.5380|70
Kundalpur Jain Temple|temple|25.1450|85.4350|55""",
"Vaishali|NP": """
Ashokan Pillar, Kolhua|monument|26.0140|85.1080|80
Vishwa Shanti Stupa, Vaishali|stupa|25.9900|85.1300|72
Buddha Relic Stupa|stupa|25.9930|85.1280|68
Abhishek Pushkarini|lake|25.9920|85.1290|60
Vaishali Archaeological Museum|museum|25.9910|85.1310|55|c4""",
},
"Chhattisgarh": {
"Raipur|CI": """
Nandan Van Jungle Safari|park|21.1600|81.7900|75
Mahant Ghasidas Museum|museum|21.2430|81.6350|62
Purkhauti Muktangan|garden|21.1700|81.7700|72
Vivekananda Sarovar (Budha Talab)|lake|21.2330|81.6300|64
Ghatarani Waterfalls|falls|20.8500|82.0700|60""",
"Jagdalpur|CI": """
Chitrakote Falls|falls|19.2060|81.7000|95
Tirathgarh Falls|falls|18.9130|81.8750|85
Kutumsar Caves|caves|18.8700|81.9300|75
Bastar Palace|palace|19.0860|82.0210|60
Anthropological Museum, Jagdalpur|museum|19.0700|82.0300|58""",
"Sirpur|CI": """
Laxman Temple, Sirpur|temple|21.3460|82.1850|85
Surang Tila|monument|21.3450|82.1800|72
Anand Prabhu Kuti Vihar|monument|21.3430|82.1870|65
Gandheshwar Temple|temple|21.3480|82.1830|60
Barnawapara Wildlife Sanctuary|park|21.4000|82.4200|70""",
"Mainpat|CI": """
Tiger Point Waterfall|falls|22.8300|83.3000|72
Tibetan Monastery, Mainpat|monastery|22.8200|83.2800|70
Fish Point|view|22.8000|83.2900|62
Mehta Point|sunset|22.7800|83.3200|66
Jaljali bouncing land|valley|22.8400|83.2700|60""",
},
"Goa": {
"Panaji|WC": """
Fontainhas Latin Quarter|town|15.4960|73.8320|85
Our Lady of the Immaculate Conception Church|church|15.4986|73.8290|82
Miramar Beach|beach|15.4830|73.8070|70
Dona Paula View Point|sunset|15.4520|73.8040|72
Mandovi River sunset cruise|sunset|15.5010|73.8300|74""",
"Old Goa|WC": """
Basilica of Bom Jesus|church|15.5009|73.9116|95
Se Cathedral|church|15.5040|73.9120|85
Church of St Francis of Assisi|church|15.5035|73.9110|72
Archaeological Museum, Old Goa|museum|15.5033|73.9105|62|c4
Divar Island|island|15.5250|73.9050|66""",
"Calangute and Baga|WC": """
Baga Beach|beach|15.5560|73.7510|90
Calangute Beach|beach|15.5440|73.7550|88
Fort Aguada|fort|15.4920|73.7730|85
Anjuna Beach and flea market|market|15.5740|73.7400|80
Chapora Fort|sunset|15.6060|73.7360|82
Vagator Beach|beach|15.6030|73.7330|76""",
"Palolem|WC": """
Palolem Beach|beach|15.0100|74.0230|92
Agonda Beach|beach|15.0440|73.9860|82
Butterfly Beach|island|15.0200|74.0000|70
Cabo de Rama Fort|fort|15.0880|73.9200|75
Cotigao Wildlife Sanctuary|park|14.9800|74.2000|58""",
"Margao|WC": """
Colva Beach|beach|15.2790|73.9220|80
Holy Spirit Church, Margao|church|15.2760|73.9600|68
Margao Municipal Market|market|15.2730|73.9580|65
Benaulim Beach|beach|15.2500|73.9250|72
Dudhsagar Falls|falls|15.3144|74.3143|90""",
},
"Gujarat": {
"Ahmedabad|GJ": """
Sabarmati Ashram|memorial|23.0600|72.5800|92
Adalaj Stepwell|monument|23.1670|72.5800|85
Sidi Saiyyed Mosque|mosque|23.0270|72.5810|72
Old city heritage walk (Pols)|town|23.0260|72.5880|78
Manek Chowk night food market|food|23.0240|72.5890|82
Sabarmati Riverfront|sunset|23.0300|72.5750|70""",
"Kutch (Bhuj)|GJ": """
White Rann of Kutch, Dhordo|desert|23.8300|69.5200|96
Kalo Dungar (Black Hill)|view|23.9300|69.8100|74
Aina Mahal|palace|23.2540|69.6680|75|c3
Prag Mahal|palace|23.2545|69.6685|72
Bhujodi craft village|village|23.2200|69.7600|68
Mandvi Beach|beach|22.8200|69.3500|70""",
"Dwarka|GJ": """
Dwarkadhish Temple|temple|22.2380|68.9680|96
Bet Dwarka|island|22.4700|69.1300|80
Nageshwar Jyotirlinga Temple|temple|22.3360|69.0870|84
Rukmini Devi Temple|temple|22.2560|68.9620|70
Gomti Ghat evening aarti|ghat|22.2370|68.9670|75
Shivrajpur Beach|beach|22.3300|68.9500|72""",
"Somnath and Gir|GJ": """
Somnath Temple|temple|20.8880|70.4010|96
Gir National Park safari|park|21.1240|70.8240|94
Triveni Sangam, Somnath|ghat|20.8900|70.4150|68
Bhalka Tirth|temple|20.9100|70.3800|62
Devalia Safari Park|park|21.1500|70.7800|76""",
"Vadodara|GJ": """
Laxmi Vilas Palace|palace|22.2940|73.1910|90
Champaner-Pavagadh Archaeological Park|fort|22.4860|73.5370|82
Baroda Museum and Picture Gallery|museum|22.3110|73.1900|68
Sayaji Baug|garden|22.3120|73.1890|62
Statue of Unity|monument|21.8380|73.7190|95""",
},
"Haryana": {
"Kurukshetra|NP": """
Brahma Sarovar|ghat|29.9610|76.8280|88
Jyotisar|temple|29.9600|76.7700|75
Kurukshetra Panorama and Science Centre|museum|29.9650|76.8350|68
Sheikh Chilli Tomb|monument|29.9760|76.8290|66
Sannihit Sarovar|lake|29.9640|76.8400|62""",
"Gurugram|NP": """
Sultanpur National Park|park|28.4630|76.8920|72
Kingdom of Dreams area and Sector 29 food street|food|28.4680|77.0690|70
Museo Camera|museum|28.4590|77.0970|62
Damdama Lake|lake|28.3040|77.1290|66
Cyber Hub|market|28.4950|77.0890|74""",
"Panchkula and Morni|NP": """
Pinjore Gardens|garden|30.7940|76.9130|85
Morni Hills and Tikkar Taal|lake|30.6950|77.0800|76
Mansa Devi Temple, Panchkula|temple|30.7180|76.8560|72
Cactus Garden, Panchkula|garden|30.6950|76.8600|58
Nada Sahib Gurudwara|gurudwara|30.6900|76.8800|66""",
"Faridabad|NP": """
Surajkund|lake|28.4830|77.2830|78
Badkhal Lake|lake|28.4230|77.2770|55
Raja Nahar Singh Palace|palace|28.3410|77.3220|62""",
},
"Himachal Pradesh": {
"Shimla|HH": """
The Ridge and Mall Road, Shimla|town|31.1048|77.1734|92
Jakhu Temple|temple|31.1010|77.1840|84
Viceregal Lodge|palace|31.1040|77.1410|80
Christ Church, Shimla|church|31.1050|77.1750|72
Kufri|valley|31.0980|77.2670|78
Kalka-Shimla toy train|ride|31.1020|77.1600|82""",
"Manali|HH": """
Hadimba Devi Temple|temple|32.2480|77.1800|88
Solang Valley|valley|32.3160|77.1570|92
Atal Tunnel and Sissu|pass|32.4000|77.1500|85
Old Manali cafes|food|32.2560|77.1780|76
Vashisht hot springs|temple|32.2640|77.1880|70
Jogini Falls|falls|32.2740|77.1900|72""",
"Dharamshala|HH": """
Tsuglagkhang (Dalai Lama Temple)|monastery|32.2330|76.3240|92
Triund trek|hill|32.2590|76.3560|85
Bhagsu Waterfall|falls|32.2470|76.3370|76
HPCA Cricket Stadium|view|32.1980|76.3250|74
Norbulingka Institute|museum|32.1930|76.3610|72
McLeod Ganj market|market|32.2370|76.3210|78""",
"Dalhousie|HH": """
Khajjiar|valley|32.5460|76.0590|92
Dainkund Peak|hill|32.5200|76.0300|78
St Johns Church, Dalhousie|church|32.5360|75.9710|62
Panchpula|falls|32.5450|75.9900|66
Kalatop Wildlife Sanctuary|park|32.5500|76.0200|70""",
"Spiti (Kaza)|HA": """
Key Monastery|monastery|32.2980|78.0120|95
Kibber village|village|32.3320|78.0090|80
Chandratal Lake|lake|32.4750|77.6170|90
Dhankar Monastery|monastery|32.0920|78.2130|78
Langza Buddha statue|view|32.2700|78.0800|74
Tabo Monastery|monastery|32.0940|78.3840|80""",
},
}
