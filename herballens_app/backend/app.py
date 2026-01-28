print("--- APP STARTING ---", flush=True)
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
import sys
import io
import functools
import logging
from datetime import datetime
from PIL import Image, ImageOps
from deep_translator import GoogleTranslator
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)

# Serve frontend files from the sibling `frontend` directory (if present)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
print(f"DEBUG: FRONTEND_DIR = {FRONTEND_DIR}", flush=True)
# Attach frontend folder to Flask's static folder so send_static_file works
app.static_folder = FRONTEND_DIR

@app.route("/")
def _serve_index():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return app.send_static_file("index.html")
    return "Frontend not found", 404

@app.route('/<path:filename>')
def _serve_frontend_file(filename):
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.exists(file_path):
        return app.send_static_file(filename)
    return "Not Found", 404

# Lazy imports for heavy libraries
tf = None
preprocess_input = None
np = None
keras = None

def init_heavy_libs():
    global tf, preprocess_input, np, keras
    if tf is None:
        print("DEBUG: init_heavy_libs() started", flush=True)
        try:
            print("DEBUG: Setting KERAS_BACKEND...", flush=True)
            os.environ["KERAS_BACKEND"] = "tensorflow"
            
            print("DEBUG: Importing tensorflow...", flush=True)
            import tensorflow as as_tf
            print("DEBUG: Importing numpy...", flush=True)
            import numpy as as_np
            print("DEBUG: Importing keras...", flush=True)
            import keras as as_keras
            print("DEBUG: Getting preprocess_input...", flush=True)
            # In Keras 3, preprocess_input might be under applications
            as_pi = as_keras.applications.efficientnet.preprocess_input

            tf = as_tf
            np = as_np
            keras = as_keras
            preprocess_input = as_pi
            print("DEBUG: Heavy libraries loaded successfully.", flush=True)
        except Exception as e:
            print(f"DEBUG: Error in init_heavy_libs: {e}", flush=True)
            import traceback
            traceback.print_exc()
            raise e

SYNONYMS = {
    "cold": ["common cold", "congestion", "flu", "runny nose", "sinusitis"],
    "cough": ["bronchitis", "coughing", "dry cough", "wet cough"],
    "rash": ["eruption"],
    "restless leg syndrome": ["leg jitters at night", "rls"],
    "retinal detachment": ["eye emergency"],
    "rheumatoid arthritis": ["autoimmune joint pain", "ra"],
    "rhinitis": ["allergic sneezing", "hay fever"],
    "rickets": ["soft bones", "vitamin d deficiency"],
    "ringworm": ["fungal circle on skin", "fungal infection"],
    "rocky mountain spotted fever": ["tick fever"],
    "rosacea": ["red face", "red skin"],
    "rubella": ["german measles"],
    "scabies": ["itchy mites", "mites", "skin mites"],
    "scarlet fever": ["strep rash"],
    "scars": ["cicatrix", "marks", "skin spots"],
    "schizophrenia": ["delusions", "hallucinations"],
    "sciatica": ["leg nerve pain", "leg pain", "lower back leg pain", "nerve pain in leg"],
    "scleroderma": ["autoimmune skin", "hard skin", "hardened skin"],
    "scoliosis": ["curved spine"],
    "scurvy": ["vitamin c deficiency"],
    "seizures": ["convulsions"],
    "sepsis": ["blood poisoning"],
    "shingles": ["herpes zoster"],
    "shock": ["low blood flow"],
    "shoulder pain": ["frozen shoulder", "joint pain"],
    "sinus": ["nasal blockage", "sinus headache", "sinusitis"],
    "sinusitis": ["nasal congestion", "sinus infection"],
    "skin": ["acne", "dermatitis", "eczema", "itching", "psoriasis", "rash"],
    "skin cancer": ["basal cell carcinoma", "melanoma"],
    "sleep apnea": ["breathing stops in sleep", "snoring"],
    "sleep walking": ["somnambulism"],
    "sleepwalking": ["somnambulism"],
    "smallpox": ["variola"],
    "snoring": ["noisy breathing during sleep", "sleep apnea", "sleep apnea support"],
    "sores": ["ulcers"],
    "sprain": ["ligament injury", "ligament pull", "ligament tear", "twisted ankle", "twisted ligament"],
    "stds": ["chlamydia", "gonorrhea", "syphilis", "venereal disease"],
    "stiff neck": ["neck pain"],
    "stomach ulcer": ["peptic ulcer"],
    "strabismus": ["crossed eyes"],
    "strain": ["muscle pull", "muscle tear"],
    "stress": ["anxiety", "mental health", "relaxation", "tension"],
    "stretch marks": ["pregnancy marks"],
    "stroke": ["brain attack", "paralysis"],
    "stye": ["eye bump", "eyelid bump"],
    "sun tanning": ["de-tan", "sun tan"],
    "sunburn": ["red skin from sun", "sun damage", "sun damaged skin", "tanning", "uv burn", "uv damage"],
    "sunstroke": ["heat exhaustion", "heat stroke"],
    "sweating": ["diaphoresis"],
    "syphilis": ["chancre"],
    "gonorrhea": ["clap"],
    "chlamydia": ["silent std"],
    "herpes": ["cold sores"],
    "hpv": ["genital warts"],
    "trichomoniasis": ["parasitic std"],
    "mononucleosis": ["kissing disease"],
    "lyme disease": ["tick bite fever"],
    "rocky mountain spotted fever": ["tick fever"],
    "sepsis": ["blood poisoning"],
    "gangrene": ["tissue death"],
    "edema": ["swelling"],
    "chills": ["shivering"],
    "sweating": ["diaphoresis"],
    "fatigue": ["exhaustion"],
    "weakness": ["asthenia"],
    "pain": ["ache"],
    "inflammation": ["swelling"],
    "itching": ["pruritus"],
    "rash": ["eruption"],
    "nausea": ["feeling like vomiting"],
    "vomiting": ["emesis"],
    "dizziness": ["lightheadedness"],
    "fainting": ["syncope"],
    "seizures": ["convulsions"],
    "tremors": ["shaking"],
    "paralysis": ["palsy"],
    "numbness": ["paresthesia"],
    "tingling": ["pins and needles"],
    "bleeding": ["hemorrhage"],
    "bruising": ["ecchymosis"],
    "lumps": ["bumps"],
    "sores": ["ulcers"],
    "wounds": ["cuts"],
    "burns": ["scalds"],
    "scars": ["cicatrix"],
    "deformity": ["malformation"],
    "allergy": ["hypersensitivity"],
    "anaphylaxis": ["severe allergic reaction"],
    "shock": ["low blood flow"],
    "malnutrition": ["poor diet"],
    "poisoning": ["intoxication"],
    "overdose": ["drug excess"],
    "injury": ["trauma"],
    "accident": ["mishap"],
    "psoriasis": ["scaly skin", "silvery scales", "thick skin"],
    "sinus": ["sinusitis", "sinus headache", "nasal blockage"],
    "sunburn": ["sun damaged skin", "tanning", "uv burn"],
    "thyroid": ["hypothyroidism", "hyperthyroidism", "goiter"],
    "varicose veins": ["swollen veins", "spider veins"],
    "warts": ["skin tags", "verruca"],
    "weight gain": ["underweight", "increase weight", "low weight"],
    "fungal infection": ["ringworm", "tinea", "athlete's foot", "skin fungus"],
    "kidney stones": ["renal calculi", "stone in kidney", "kidney pain"],
    "vertigo": ["dizziness", "spinning sensation", "giddiness"],
    "gastritis": ["stomach lining inflammation", "burning stomach"],
    "worms": ["intestinal parasites", "stomach worms"],
    "gray hair": ["premature graying", "white hair"],
    "lice": ["head lice", "pediculosis"],
    "sciatica": ["nerve pain in leg", "lower back leg pain"],
    "gastric": ["gas problem", "flatulence"],
    "irregular periods": ["menstrual irregularity", "delayed periods"],
    "leucorrhea": ["white discharge"],
    "conjunctivitis": ["pink eye", "eye infection", "red eyes"],
    "tinnitus": ["ringing in ears", "ear noise"],
    "nosebleed": ["bleeding from nose", "epistaxis"],
    "prickly heat": ["heat rash", "sweat rash"],
    "boils": ["skin abscess", "furuncle"],
    "wrinkles": ["aging skin", "fine lines"],
    "dry skin": ["xerosis", "rough skin"],
    "osteoporosis": ["weak bones", "bone density"],
    "sprain": ["twisted ankle", "ligament injury"],
    "palpitations": ["racing heart", "irregular heartbeat"],
    "prostate": ["enlarged prostate", "bph"],
    "infertility": ["difficulty conceiving", "reproductive health"],
    "muscle cramps": ["muscle spasm", "leg cramps"],
    "bad breath": ["halitosis", "mouth odor"],
    "body odor": ["sweat smell", "underarm odor"],
    "cracked heels": ["heel fissures", "dry heels"],
    "chapped lips": ["dry lips", "cracked lips"],
    "morning sickness": ["pregnancy nausea", "vomiting in pregnancy"],
    "motion sickness": ["travel sickness", "sea sickness", "car sickness"],
    "hiccups": ["hiccough"],
    "snoring": ["sleep apnea support"],
    "mosquito bites": ["insect bites", "bug bites"],
    "bee sting": ["wasp sting"],
    "sunstroke": ["heat stroke", "heat exhaustion"],
    "leg swelling": ["edema", "swollen legs", "water retention"],
    "malaria": ["shivering fever", "intermittent fever"],
    "typhoid": ["enteric fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint fever"],
    "chronic fatigue": ["cfs", "constant tiredness"],
    "fibromyalgia": ["muscle pain syndrome"],
    "lupus": ["sle", "autoimmune skin"],
    "rheumatoid arthritis": ["ra", "autoimmune joint pain"],
    "osteoarthritis": ["wear and tear arthritis"],
    "alzheimer": ["memory loss", "dementia support"],
    "parkinson": ["tremors", "shaking palsy"],
    "glaucoma": ["eye pressure"],
    "macular degeneration": ["vision loss", "amd"],
    "low libido": ["sex drive", "sexual health"],
    "premature ejaculation": ["sexual stamina"],
    "erectile dysfunction": ["ed", "male health"],
    "morning fatigue": ["waking up tired"],
    "brain fog": ["mental clarity", "confusion"],
    "pcos": ["pcod", "hormonal imbalance"],
    "menopause": ["hot flashes", "night sweats"],
    "kidney health": ["renal support"],
    "gallstones": ["gallbladder pain"],
    "anxiety": ["nervousness", "panic", "worry"],
    "scars": ["marks", "skin spots"],
    "stretch marks": ["pregnancy marks"],
    "dark spots": ["pigmentation", "melasma"],
    "sun tanning": ["de-tan", "sun tan"],
    "bruise": ["contusion", "blue mark"],
    "blister": ["skin bubble"],
    "insect sting": ["spider bite", "wasp sting"],
    "poison ivy": ["skin rash from plant"],
    "chickenpox": ["varicella"],
    "measles": ["rubeola"],
    "mumps": ["parotitis"],
    "pneumonia": ["chest infection", "lung congestion"],
    "bronchitis": ["chest cold", "inflamed lungs"],
    "tuberculosis": ["tb", "chronic cough"],
    "low platelet": ["thrombocytopenia"],
    "high uric acid": ["joint crystals", "hyperuricemia"],
    "liver cirrhosis": ["damaged liver"],
    "fatty liver": ["steatosis"],
    "gallbladder": ["bile support"],
    "pancreas": ["pancreatitis support"],
    "stomach ulcer": ["peptic ulcer"],
    "bloody stools": ["melena", "blood in poop"],
    "painful urination": ["dysuria"],
    "bladder infection": ["cystitis"],
    "vaginal infection": ["yeast infection", "thrush"],
    "ear wax": ["blocked ear"],
    "stye": ["eye bump"],
    "cataract": ["cloudy vision"],
    "dry mouth": ["xerostomia"],
    "tongue coating": ["white tongue"],
    "stiff neck": ["neck pain"],
    "shoulder pain": ["frozen shoulder"],
    "knee pain": ["patella pain"],
    "heel pain": ["plantar fasciitis"],
    "nail fungus": ["onychomycosis"],
    "brittle nails": ["weak nails"],
    "underweight": ["thin", "gain weight"],
    "obesity": ["overweight", "fat loss"],
    "insomnia": ["sleeplessness", "sleep disorder", "can't sleep"],
    "snoring": ["sleep apnea", "noisy breathing during sleep"],
    "nightmares": ["bad dreams", "sleep terror"],
    "sleep walking": ["somnambulism"],
    "restless leg syndrome": ["rls", "leg jitters at night"],
    "excessive sweating": ["hyperhidrosis"],
    "heat rash": ["prickly heat", "miliaria"],
    "chickenpox scars": ["pockmarks"],
    "scabies": ["itchy mites"],
    "ringworm": ["fungal circle on skin"],
    "athlete's foot": ["tinea pedis", "foot fungus"],
    "jock itch": ["groin fungus"],
    "nail biting": ["onychophagia"],
    "hangnail": ["torn cuticle"],
    "ingrown nail": ["onychocryptosis"],
    "callus": ["hard skin", "corns"],
    "blisters": ["friction bubbles"],
    "sunburn": ["uv damage", "red skin from sun"],
    "frostbite": ["cold injury"],
    "hypothermia": ["low body temperature"],
    "dehydration": ["lack of water", "thirst"],
    "scurvy": ["vitamin c deficiency"],
    "rickets": ["vitamin d deficiency"],
    "beriberi": ["vitamin b1 deficiency"],
    "pellagra": ["vitamin b3 deficiency"],
    "night blindness": ["vitamin a deficiency"],
    "goiter": ["swollen neck", "iodine deficiency"],
    "anorexia": ["eating disorder", "loss of appetite"],
    "bulimia": ["binge eating", "purging"],
    "food poisoning": ["stomach flu", "contaminated food"],
    "indigestion": ["dyspepsia", "upset stomach"],
    "flatulence": ["gas", "bloating", "farting"],
    "belching": ["burping"],
    "heartburn": ["acid reflux", "chest burning"],
    "hiccups": ["singultus"],
    "colic": ["baby crying from gas"],
    "diarrhea": ["loose stools", "dysentery"],
    "constipation": ["hard stools", "difficulty pooping"],
    "piles": ["hemorrhoids", "anal itching"],
    "fissure": ["anal tear"],
    "fistula": ["abnormal passage"],
    "hernia": ["bulge in abdomen", "rupture"],
    "appendicitis": ["right side stomach pain"],
    "peritonitis": ["abdominal lining inflammation"],
    "jaundice": ["yellow skin", "liver yellowing"],
    "hepatitis": ["liver inflammation"],
    "cirrhosis": ["liver scarring"],
    "fatty liver": ["hepatic steatosis"],
    "gallstones": ["cholelithiasis"],
    "kidney stones": ["nephrolithiasis", "renal stones"],
    "uti": ["bladder infection", "painful pee"],
    "cystitis": ["inflamed bladder"],
    "urethritis": ["inflamed urethra"],
    "prostatitis": ["inflamed prostate"],
    "enlarged prostate": ["bph"],
    "erectile dysfunction": ["impotence"],
    "premature ejaculation": ["early finish"],
    "low sperm count": ["oligospermia"],
    "infertility": ["unable to conceive"],
    "menstrual cramps": ["dysmenorrhea", "period pain"],
    "heavy periods": ["menorrhagia"],
    "irregular periods": ["menstrual irregularity"],
    "pcos": ["polycystic ovary syndrome"],
    "endometriosis": ["uterine lining growth outside"],
    "fibroids": ["uterine tumors"],
    "vaginal discharge": ["leucorrhea"],
    "yeast infection": ["vaginal thrush"],
    "menopause": ["end of periods"],
    "morning sickness": ["nausea in pregnancy"],
    "postpartum depression": ["baby blues"],
    "mastitis": ["breast infection"],
    "breast lumps": ["fibroadenoma"],
    "ovarian cysts": ["fluid sacs on ovary"],
    "pelvic inflammatory disease": ["pid"],
    "stds": ["venereal disease", "syphilis", "gonorrhea", "chlamydia"],
    "hiv": ["human immunodeficiency virus", "aids"],
    "common cold": ["coryza", "runny nose"],
    "flu": ["influenza", "viral fever"],
    "sinusitis": ["sinus infection", "nasal congestion"],
    "tonsillitis": ["swollen tonsils", "throat pain"],
    "laryngitis": ["loss of voice", "hoarseness"],
    "pharyngitis": ["sore throat"],
    "bronchitis": ["chest congestion"],
    "asthma": ["wheezing", "shortness of breath"],
    "pneumonia": ["lung infection"],
    "tuberculosis": ["consumption", "chronic cough with blood"],
    "emphysema": ["copd", "damaged air sacs"],
    "pleurisy": ["lung lining inflammation"],
    "high blood pressure": ["hypertension"],
    "low blood pressure": ["hypotension"],
    "anemia": ["low iron", "pale skin"],
    "leukemia": ["blood cancer"],
    "hemophilia": ["bleeding disorder"],
    "varicose veins": ["twisted veins"],
    "thrombosis": ["blood clot"],
    "atherosclerosis": ["hardened arteries"],
    "angina": ["chest pain from heart"],
    "heart attack": ["myocardial infarction"],
    "heart failure": ["congestive heart failure"],
    "arrhythmia": ["irregular heartbeat"],
    "palpitations": ["racing heart"],
    "murmur": ["abnormal heart sound"],
    "stroke": ["brain attack", "paralysis"],
    "migraine": ["severe headache"],
    "tension headache": ["stress headache"],
    "cluster headache": ["eye pain headache"],
    "vertigo": ["dizziness", "spinning head"],
    "epilepsy": ["seizures", "fits"],
    "parkinson's": ["tremors", "shaking hands"],
    "alzheimer's": ["dementia", "memory loss"],
    "multiple sclerosis": ["ms", "nerve damage"],
    "meningitis": ["brain lining inflammation"],
    "encephalitis": ["brain inflammation"],
    "neuralgia": ["nerve pain"],
    "sciatica": ["leg nerve pain"],
    "neuropathy": ["tingling in hands/feet"],
    "cerebral palsy": ["motor disability"],
    "autism": ["developmental disorder"],
    "adhd": ["hyperactivity", "lack of focus"],
    "dyslexia": ["reading difficulty"],
    "depression": ["sadness", "low mood"],
    "anxiety": ["panic attacks", "worry"],
    "bipolar disorder": ["manic depression"],
    "schizophrenia": ["hallucinations", "delusions"],
    "ocd": ["obsessive compulsive disorder"],
    "ptsd": ["trauma stress"],
    "phobias": ["extreme fears"],
    "insomnia": ["sleep deprivation"],
    "narcolepsy": ["sudden sleep"],
    "sleep apnea": ["breathing stops in sleep"],
    "conjunctivitis": ["pink eye"],
    "stye": ["eyelid bump"],
    "cataract": ["cloudy lens"],
    "glaucoma": ["high eye pressure"],
    "macular degeneration": ["loss of central vision"],
    "color blindness": ["cannot see colors"],
    "astigmatism": ["blurred vision"],
    "myopia": ["nearsightedness"],
    "hyperopia": ["farsightedness"],
    "strabismus": ["crossed eyes"],
    "tinnitus": ["ringing in ears"],
    "otitis media": ["ear infection"],
    "earwax buildup": ["blocked ears"],
    "hearing loss": ["deafness"],
    "labyrinthitis": ["inner ear balance problem"],
    "rhinitis": ["hay fever", "allergic sneezing"],
    "nosebleed": ["epistaxis"],
    "bad breath": ["halitosis"],
    "toothache": ["dental pain"],
    "gum disease": ["gingivitis", "periodontitis"],
    "cavities": ["tooth decay"],
    "mouth ulcers": ["canker sores"],
    "thrush": ["oral yeast"],
    "dry mouth": ["xerostomia"],
    "tmj": ["jaw pain"],
    "acne": ["pimples", "zits"],
    "eczema": ["dermatitis", "dry itchy skin"],
    "psoriasis": ["scaly skin patches"],
    "hives": ["urticaria", "itchy welts"],
    "rosacea": ["red face"],
    "vitiligo": ["white skin patches"],
    "melasma": ["brown skin spots"],
    "alopecia": ["hair loss", "baldness"],
    "dandruff": ["flaky scalp"],
    "lice": ["head parasites"],
    "scabies": ["skin mites"],
    "warts": ["hpv bumps"],
    "moles": ["skin spots", "nevus"],
    "skin cancer": ["melanoma", "basal cell carcinoma"],
    "arthritis": ["joint inflammation"],
    "osteoarthritis": ["joint wear and tear"],
    "rheumatoid arthritis": ["autoimmune joint pain"],
    "gout": ["uric acid in joints"],
    "osteoporosis": ["brittle bones"],
    "rickets": ["soft bones"],
    "fibromyalgia": ["widespread muscle pain"],
    "lupus": ["autoimmune disease"],
    "scleroderma": ["hard skin", "autoimmune skin"],
    "back pain": ["lumbago", "spinal ache"],
    "neck pain": ["stiff neck", "cervical pain"],
    "shoulder pain": ["frozen shoulder", "joint pain"],
    "tennis elbow": ["elbow inflammation"],
    "carpal tunnel": ["wrist pain", "nerve compression"],
    "bursitis": ["joint swelling"],
    "sprain": ["twisted ligament"],
    "strain": ["muscle tear"],
    "fracture": ["broken bone"],
    "dislocation": ["joint displacement"],
    "scoliosis": ["curved spine"],
    "kyphosis": ["hunchback"],
    "bunions": ["toe deformity"],
    "flat feet": ["fallen arches"],
    "plantar fasciitis": ["heel pain"],
    "muscular dystrophy": ["muscle wasting"],
    "myasthenia gravis": ["muscle weakness"],
    "hernia": ["abdominal bulge"],
    "whooping cough": ["pertussis"],
    "scarlet fever": ["strep rash"],
    "diphtheria": ["throat membrane"],
    "tetanus": ["lockjaw"],
    "polio": ["paralysis virus"],
    "cholera": ["severe diarrhea"],
    "typhoid": ["enteric fever"],
    "dysentery": ["bloody diarrhea"],
    "malaria": ["mosquito fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint pain fever"],
    "yellow fever": ["viral jaundice"],
    "zika": ["microcephaly virus"],
    "ebola": ["hemorrhagic fever"],
    "anthrax": ["bacterial infection"],
    "rabies": ["hydrophobia"],
    "leprosy": ["skin numbness"],
    "smallpox": ["variola"],
    "measles": ["rubeola"],
    "mumps": ["parotitis"],
    "rubella": ["german measles"],
    "chickenpox": ["varicella"],
    "shingles": ["herpes zoster"],
    "herpes simplex": ["cold sores"],
    "syphilis": ["venereal disease"],
    "gonorrhea": ["clap"],
    "chlamydia": ["std"],
    "trichomoniasis": ["vaginal parasite"],
    "hiv": ["aids"],
    "hepatitis a": ["liver virus a"],
    "hepatitis b": ["liver virus b"],
    "hepatitis c": ["liver virus c"],
    "cirrhosis": ["liver scarring"],
    "fatty liver": ["steatosis"],
    "gallstones": ["cholelithiasis"],
    "pancreatitis": ["inflamed pancreas"],
    "gastritis": ["stomach inflammation"],
    "peptic ulcer": ["stomach sore"],
    "ibs": ["irritable bowel syndrome"],
    "crohn's disease": ["bowel inflammation"],
    "ulcerative colitis": ["colon sores"],
    "celiac disease": ["gluten intolerance"],
    "diverticulitis": ["colon pouches"],
    "appendicitis": ["right side pain"],
    "peritonitis": ["abdominal lining inflammation"],
    "kidney failure": ["renal failure"],
    "kidney stones": ["renal calculi"],
    "uti": ["urinary infection"],
    "cystitis": ["bladder infection"],
    "nephritis": ["kidney inflammation"],
    "enlarged prostate": ["bph"],
    "prostate cancer": ["prostate tumor"],
    "erectile dysfunction": ["impotence"],
    "premature ejaculation": ["early finish"],
    "low libido": ["low sex drive"],
    "infertility": ["sterility"],
    "pcos": ["ovarian cysts"],
    "endometriosis": ["uterine growth outside"],
    "fibroids": ["uterine tumors"],
    "menopause": ["hot flashes"],
    "pms": ["premenstrual syndrome"],
    "vaginitis": ["vaginal inflammation"],
    "cervical cancer": ["cervix tumor"],
    "breast cancer": ["breast tumor"],
    "anemia": ["low blood count"],
    "leukemia": ["blood cancer"],
    "lymphoma": ["lymph node cancer"],
    "hemophilia": ["bleeding disorder"],
    "thrombosis": ["blood clot"],
    "varicose veins": ["twisted veins"],
    "hypertension": ["high bp"],
    "hypotension": ["low bp"],
    "atherosclerosis": ["clogged arteries"],
    "angina": ["chest pain"],
    "heart attack": ["mi"],
    "heart failure": ["chf"],
    "arrhythmia": ["irregular heart beat"],
    "murmur": ["heart sound"],
    "pericarditis": ["heart lining inflammation"],
    "stroke": ["brain attack"],
    "migraine": ["severe head pain"],
    "vertigo": ["dizziness"],
    "epilepsy": ["seizures"],
    "parkinson's": ["tremors"],
    "alzheimer's": ["dementia"],
    "multiple sclerosis": ["ms"],
    "als": ["lou gehrig's disease"],
    "huntington's disease": ["brain decay"],
    "meningitis": ["brain lining infection"],
    "encephalitis": ["brain infection"],
    "neuropathy": ["nerve damage"],
    "neuralgia": ["nerve pain"],
    "sciatica": ["leg pain"],
    "cerebral palsy": ["motor disability"],
    "autism": ["developmental disorder"],
    "adhd": ["hyperactivity"],
    "depression": ["melancholy"],
    "anxiety": ["nervousness"],
    "bipolar disorder": ["mood swings"],
    "schizophrenia": ["delusions"],
    "ocd": ["obsessions"],
    "ptsd": ["trauma"],
    "anorexia": ["starvation"],
    "bulimia": ["purging"],
    "insomnia": ["sleeplessness"],
    "sleep apnea": ["snoring"],
    "narcolepsy": ["sleep attacks"],
    "macular degeneration": ["vision loss"],
    "glaucoma": ["eye pressure"],
    "cataract": ["cloudy lens"],
    "retinal detachment": ["eye emergency"],
    "conjunctivitis": ["pink eye"],
    "stye": ["eyelid bump"],
    "tinnitus": ["ringing in ears"],
    "otitis": ["ear infection"],
    "hearing loss": ["deafness"],
    "labyrinthitis": ["balance problem"],
    "rhinitis": ["hay fever"],
    "sinusitis": ["sinus infection"],
    "tonsillitis": ["throat infection"],
    "laryngitis": ["voice loss"],
    "bronchitis": ["chest cold"],
    "asthma": ["wheezing"],
    "pneumonia": ["lung infection"],
    "emphysema": ["copd"],
    "tuberculosis": ["tb"],
    "lung cancer": ["lung tumor"],
    "cystic fibrosis": ["mucus disease"],
    "sleepwalking": ["somnambulism"],
    "night terrors": ["sleep fear"],
    "eczema": ["dermatitis"],
    "psoriasis": ["scaly skin"],
    "hives": ["urticaria"],
    "acne": ["pimples"],
    "rosacea": ["red skin"],
    "vitiligo": ["white patches"],
    "alopecia": ["hair loss"],
    "dandruff": ["flaky scalp"],
    "scabies": ["mites"],
    "lice": ["head parasites"],
    "warts": ["hpv"],
    "ringworm": ["fungal infection"],
    "athlete's foot": ["foot fungus"],
    "nail fungus": ["onychomycosis"],
    "poison ivy": ["plant rash"],
    "sunburn": ["sun damage"],
    "heatstroke": ["overheating"],
    "hypothermia": ["freezing"],
    "dehydration": ["thirst"],
    "obesity": ["overweight"],
    "diabetes": ["high sugar"],
    "thyroid": ["hormone problem"],
    "cushing's syndrome": ["cortisol excess"],
    "addison's disease": ["adrenal failure"],
    "acromegaly": ["growth hormone excess"],
    "gigantism": ["excessive growth"],
    "dwarfism": ["short stature"],
    "osteoporosis": ["weak bones"],
    "rickets": ["soft bones"],
    "scurvy": ["vitamin c deficiency"],
    "beriberi": ["vitamin b1 deficiency"],
    "pellagra": ["vitamin b3 deficiency"],
    "night blindness": ["vitamin a deficiency"],
    "goiter": ["iodine deficiency"],
    "iron deficiency": ["anemia"],
    "hypoglycemia": ["low sugar"],
    "hyperglycemia": ["high sugar"],
    "lactose intolerance": ["milk allergy"],
    "food poisoning": ["contaminated food"],
    "sepsis": ["blood poisoning"],
    "shock": ["low blood flow"],
    "anaphylaxis": ["severe allergy"],
    "poisoning": ["toxic substance"],
    "overdose": ["drug excess"],
    "burn": ["scald"],
    "fracture": ["broken bone"],
    "dislocation": ["joint pop"],
    "sprain": ["ligament pull"],
    "strain": ["muscle pull"],
    "bruise": ["contusion"],
    "wound": ["cut"],
    "bite": ["insect sting", "animal bite"],
    "gray hair": ["premature graying", "white hair"],
    "lice": ["head lice", "pediculosis"],
    "sciatica": ["nerve pain in leg", "lower back leg pain"],
    "gastric": ["gas problem", "flatulence"],
    "irregular periods": ["menstrual irregularity", "delayed periods"],
    "leucorrhea": ["white discharge"],
    "conjunctivitis": ["pink eye", "eye infection", "red eyes"],
    "tinnitus": ["ringing in ears", "ear noise"],
    "nosebleed": ["bleeding from nose", "epistaxis"],
    "prickly heat": ["heat rash", "sweat rash"],
    "boils": ["skin abscess", "furuncle"],
    "wrinkles": ["aging skin", "fine lines"],
    "dry skin": ["xerosis", "rough skin"],
    "osteoporosis": ["weak bones", "bone density"],
    "sprain": ["twisted ankle", "ligament injury"],
    "palpitations": ["racing heart", "irregular heartbeat"],
    "prostate": ["enlarged prostate", "bph"],
    "infertility": ["difficulty conceiving", "reproductive health"],
    "muscle cramps": ["muscle spasm", "leg cramps"],
    "bad breath": ["halitosis", "mouth odor"],
    "body odor": ["sweat smell", "underarm odor"],
    "cracked heels": ["heel fissures", "dry heels"],
    "chapped lips": ["dry lips", "cracked lips"],
    "morning sickness": ["pregnancy nausea", "vomiting in pregnancy"],
    "motion sickness": ["travel sickness", "sea sickness", "car sickness"],
    "hiccups": ["hiccough"],
    "snoring": ["sleep apnea support"],
    "mosquito bites": ["insect bites", "bug bites"],
    "bee sting": ["wasp sting"],
    "sunstroke": ["heat stroke", "heat exhaustion"],
    "leg swelling": ["edema", "swollen legs", "water retention"],
    "malaria": ["shivering fever", "intermittent fever"],
    "typhoid": ["enteric fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint fever"],
    "chronic fatigue": ["cfs", "constant tiredness"],
    "fibromyalgia": ["muscle pain syndrome"],
    "lupus": ["sle", "autoimmune skin"],
    "rheumatoid arthritis": ["ra", "autoimmune joint pain"],
    "osteoarthritis": ["wear and tear arthritis"],
    "alzheimer": ["memory loss", "dementia support"],
    "parkinson": ["tremors", "shaking palsy"],
    "glaucoma": ["eye pressure"],
    "macular degeneration": ["vision loss", "amd"],
    "low libido": ["sex drive", "sexual health"],
    "premature ejaculation": ["sexual stamina"],
    "erectile dysfunction": ["ed", "male health"],
    "morning fatigue": ["waking up tired"],
    "brain fog": ["mental clarity", "confusion"],
    "pcos": ["pcod", "hormonal imbalance"],
    "menopause": ["hot flashes", "night sweats"],
    "kidney health": ["renal support"],
    "gallstones": ["gallbladder pain"],
    "anxiety": ["nervousness", "panic", "worry"],
    "scars": ["marks", "skin spots"],
    "stretch marks": ["pregnancy marks"],
    "dark spots": ["pigmentation", "melasma"],
    "sun tanning": ["de-tan", "sun tan"],
    "bruise": ["contusion", "blue mark"],
    "blister": ["skin bubble"],
    "insect sting": ["spider bite", "wasp sting"],
    "poison ivy": ["skin rash from plant"],
    "chickenpox": ["varicella"],
    "measles": ["rubeola"],
    "mumps": ["parotitis"],
    "pneumonia": ["chest infection", "lung congestion"],
    "bronchitis": ["chest cold", "inflamed lungs"],
    "tuberculosis": ["tb", "chronic cough"],
    "low platelet": ["thrombocytopenia"],
    "high uric acid": ["joint crystals", "hyperuricemia"],
    "liver cirrhosis": ["damaged liver"],
    "fatty liver": ["steatosis"],
    "gallbladder": ["bile support"],
    "pancreas": ["pancreatitis support"],
    "stomach ulcer": ["peptic ulcer"],
    "bloody stools": ["melena", "blood in poop"],
    "painful urination": ["dysuria"],
    "bladder infection": ["cystitis"],
    "vaginal infection": ["yeast infection", "thrush"],
    "ear wax": ["blocked ear"],
    "stye": ["eye bump"],
    "cataract": ["cloudy vision"],
    "dry mouth": ["xerostomia"],
    "tongue coating": ["white tongue"],
    "stiff neck": ["neck pain"],
    "shoulder pain": ["frozen shoulder"],
    "knee pain": ["patella pain"],
    "heel pain": ["plantar fasciitis"],
    "nail fungus": ["onychomycosis"],
    "brittle nails": ["weak nails"],
    "underweight": ["thin", "gain weight"],
    "obesity": ["overweight", "fat loss"],
    "insomnia": ["sleeplessness", "sleep disorder", "can't sleep"],
    "snoring": ["sleep apnea", "noisy breathing during sleep"],
    "nightmares": ["bad dreams", "sleep terror"],
    "sleep walking": ["somnambulism"],
    "restless leg syndrome": ["rls", "leg jitters at night"],
    "excessive sweating": ["hyperhidrosis"],
    "heat rash": ["prickly heat", "miliaria"],
    "chickenpox scars": ["pockmarks"],
    "scabies": ["itchy mites"],
    "ringworm": ["fungal circle on skin"],
    "athlete's foot": ["tinea pedis", "foot fungus"],
    "jock itch": ["groin fungus"],
    "nail biting": ["onychophagia"],
    "hangnail": ["torn cuticle"],
    "ingrown nail": ["onychocryptosis"],
    "callus": ["hard skin", "corns"],
    "blisters": ["friction bubbles"],
    "sunburn": ["uv damage", "red skin from sun"],
    "frostbite": ["cold injury"],
    "hypothermia": ["low body temperature"],
    "dehydration": ["lack of water", "thirst"],
    "scurvy": ["vitamin c deficiency"],
    "rickets": ["vitamin d deficiency"],
    "beriberi": ["vitamin b1 deficiency"],
    "pellagra": ["vitamin b3 deficiency"],
    "night blindness": ["vitamin a deficiency"],
    "goiter": ["swollen neck", "iodine deficiency"],
    "anorexia": ["eating disorder", "loss of appetite"],
    "bulimia": ["binge eating", "purging"],
    "food poisoning": ["stomach flu", "contaminated food"],
    "indigestion": ["dyspepsia", "upset stomach"],
    "flatulence": ["gas", "bloating", "farting"],
    "belching": ["burping"],
    "heartburn": ["acid reflux", "chest burning"],
    "hiccups": ["singultus"],
    "colic": ["baby crying from gas"],
    "diarrhea": ["loose stools", "dysentery"],
    "constipation": ["hard stools", "difficulty pooping"],
    "piles": ["hemorrhoids", "anal itching"],
    "fissure": ["anal tear"],
    "fistula": ["abnormal passage"],
    "hernia": ["bulge in abdomen", "rupture"],
    "appendicitis": ["right side stomach pain"],
    "peritonitis": ["abdominal lining inflammation"],
    "jaundice": ["yellow skin", "liver yellowing"],
    "hepatitis": ["liver inflammation"],
    "cirrhosis": ["liver scarring"],
    "fatty liver": ["hepatic steatosis"],
    "gallstones": ["cholelithiasis"],
    "kidney stones": ["nephrolithiasis", "renal stones"],
    "uti": ["bladder infection", "painful pee"],
    "cystitis": ["inflamed bladder"],
    "urethritis": ["inflamed urethra"],
    "prostatitis": ["inflamed prostate"],
    "enlarged prostate": ["bph"],
    "erectile dysfunction": ["impotence"],
    "premature ejaculation": ["early finish"],
    "low sperm count": ["oligospermia"],
    "infertility": ["unable to conceive"],
    "menstrual cramps": ["dysmenorrhea", "period pain"],
    "heavy periods": ["menorrhagia"],
    "irregular periods": ["menstrual irregularity"],
    "pcos": ["polycystic ovary syndrome"],
    "endometriosis": ["uterine lining growth outside"],
    "fibroids": ["uterine tumors"],
    "vaginal discharge": ["leucorrhea"],
    "yeast infection": ["vaginal thrush"],
    "menopause": ["end of periods"],
    "morning sickness": ["nausea in pregnancy"],
    "postpartum depression": ["baby blues"],
    "mastitis": ["breast infection"],
    "breast lumps": ["fibroadenoma"],
    "ovarian cysts": ["fluid sacs on ovary"],
    "pelvic inflammatory disease": ["pid"],
    "stds": ["venereal disease", "syphilis", "gonorrhea", "chlamydia"],
    "hiv": ["human immunodeficiency virus", "aids"],
    "common cold": ["coryza", "runny nose"],
    "flu": ["influenza", "viral fever"],
    "sinusitis": ["sinus infection", "nasal congestion"],
    "tonsillitis": ["swollen tonsils", "throat pain"],
    "laryngitis": ["loss of voice", "hoarseness"],
    "pharyngitis": ["sore throat"],
    "bronchitis": ["chest congestion"],
    "asthma": ["wheezing", "shortness of breath"],
    "pneumonia": ["lung infection"],
    "tuberculosis": ["consumption", "chronic cough with blood"],
    "emphysema": ["copd", "damaged air sacs"],
    "pleurisy": ["lung lining inflammation"],
    "high blood pressure": ["hypertension"],
    "low blood pressure": ["hypotension"],
    "anemia": ["low iron", "pale skin"],
    "leukemia": ["blood cancer"],
    "hemophilia": ["bleeding disorder"],
    "varicose veins": ["twisted veins"],
    "thrombosis": ["blood clot"],
    "atherosclerosis": ["hardened arteries"],
    "angina": ["chest pain from heart"],
    "heart attack": ["myocardial infarction"],
    "heart failure": ["congestive heart failure"],
    "arrhythmia": ["irregular heartbeat"],
    "palpitations": ["racing heart"],
    "murmur": ["abnormal heart sound"],
    "stroke": ["brain attack", "paralysis"],
    "migraine": ["severe headache"],
    "tension headache": ["stress headache"],
    "cluster headache": ["eye pain headache"],
    "vertigo": ["dizziness", "spinning head"],
    "epilepsy": ["seizures", "fits"],
    "parkinson's": ["tremors", "shaking hands"],
    "alzheimer's": ["dementia", "memory loss"],
    "multiple sclerosis": ["ms", "nerve damage"],
    "meningitis": ["brain lining inflammation"],
    "encephalitis": ["brain inflammation"],
    "neuralgia": ["nerve pain"],
    "sciatica": ["leg nerve pain"],
    "neuropathy": ["tingling in hands/feet"],
    "cerebral palsy": ["motor disability"],
    "autism": ["developmental disorder"],
    "adhd": ["hyperactivity", "lack of focus"],
    "dyslexia": ["reading difficulty"],
    "depression": ["sadness", "low mood"],
    "anxiety": ["panic attacks", "worry"],
    "bipolar disorder": ["manic depression"],
    "schizophrenia": ["hallucinations", "delusions"],
    "ocd": ["obsessive compulsive disorder"],
    "ptsd": ["trauma stress"],
    "phobias": ["extreme fears"],
    "insomnia": ["sleep deprivation"],
    "narcolepsy": ["sudden sleep"],
    "sleep apnea": ["breathing stops in sleep"],
    "conjunctivitis": ["pink eye"],
    "stye": ["eyelid bump"],
    "cataract": ["cloudy lens"],
    "glaucoma": ["high eye pressure"],
    "macular degeneration": ["loss of central vision"],
    "color blindness": ["cannot see colors"],
    "astigmatism": ["blurred vision"],
    "myopia": ["nearsightedness"],
    "hyperopia": ["farsightedness"],
    "strabismus": ["crossed eyes"],
    "tinnitus": ["ringing in ears"],
    "otitis media": ["ear infection"],
    "earwax buildup": ["blocked ears"],
    "hearing loss": ["deafness"],
    "labyrinthitis": ["inner ear balance problem"],
    "rhinitis": ["hay fever", "allergic sneezing"],
    "nosebleed": ["epistaxis"],
    "bad breath": ["halitosis"],
    "toothache": ["dental pain"],
    "gum disease": ["gingivitis", "periodontitis"],
    "cavities": ["tooth decay"],
    "mouth ulcers": ["canker sores"],
    "thrush": ["oral yeast"],
    "dry mouth": ["xerostomia"],
    "tmj": ["jaw pain"],
    "acne": ["pimples", "zits"],
    "eczema": ["dermatitis", "dry itchy skin"],
    "psoriasis": ["scaly skin patches"],
    "hives": ["urticaria", "itchy welts"],
    "rosacea": ["red face"],
    "vitiligo": ["white skin patches"],
    "melasma": ["brown skin spots"],
    "alopecia": ["hair loss", "baldness"],
    "dandruff": ["flaky scalp"],
    "lice": ["head parasites"],
    "scabies": ["skin mites"],
    "warts": ["hpv bumps"],
    "moles": ["skin spots", "nevus"],
    "skin cancer": ["melanoma", "basal cell carcinoma"],
    "arthritis": ["joint inflammation"],
    "osteoarthritis": ["joint wear and tear"],
    "rheumatoid arthritis": ["autoimmune joint pain"],
    "gout": ["uric acid in joints"],
    "osteoporosis": ["brittle bones"],
    "rickets": ["soft bones"],
    "fibromyalgia": ["widespread muscle pain"],
    "lupus": ["autoimmune disease"],
    "scleroderma": ["hard skin", "autoimmune skin"],
    "back pain": ["lumbago", "spinal ache"],
    "neck pain": ["stiff neck", "cervical pain"],
    "shoulder pain": ["frozen shoulder", "joint pain"],
    "tennis elbow": ["elbow inflammation"],
    "carpal tunnel": ["wrist pain", "nerve compression"],
    "bursitis": ["joint swelling"],
    "sprain": ["twisted ligament"],
    "strain": ["muscle tear"],
    "fracture": ["broken bone"],
    "dislocation": ["joint displacement"],
    "scoliosis": ["curved spine"],
    "kyphosis": ["hunchback"],
    "bunions": ["toe deformity"],
    "flat feet": ["fallen arches"],
    "plantar fasciitis": ["heel pain"],
    "muscular dystrophy": ["muscle wasting"],
    "myasthenia gravis": ["muscle weakness"],
    "hernia": ["abdominal bulge"],
    "whooping cough": ["pertussis"],
    "scarlet fever": ["strep rash"],
    "diphtheria": ["throat membrane"],
    "tetanus": ["lockjaw"],
    "polio": ["paralysis virus"],
    "cholera": ["severe diarrhea"],
    "typhoid": ["enteric fever"],
    "dysentery": ["bloody diarrhea"],
    "malaria": ["mosquito fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint pain fever"],
    "yellow fever": ["viral jaundice"],
    "zika": ["microcephaly virus"],
    "ebola": ["hemorrhagic fever"],
    "anthrax": ["bacterial infection"],
    "rabies": ["hydrophobia"],
    "leprosy": ["skin numbness"],
    "smallpox": ["variola"],
    "measles": ["rubeola"],
    "mumps": ["parotitis"],
    "rubella": ["german measles"],
    "chickenpox": ["varicella"],
    "shingles": ["herpes zoster"],
    "herpes simplex": ["cold sores"],
    "syphilis": ["venereal disease"],
    "gonorrhea": ["clap"],
    "chlamydia": ["std"],
    "trichomoniasis": ["vaginal parasite"],
    "hiv": ["aids"],
    "hepatitis a": ["liver virus a"],
    "hepatitis b": ["liver virus b"],
    "hepatitis c": ["liver virus c"],
    "cirrhosis": ["liver scarring"],
    "fatty liver": ["steatosis"],
    "gallstones": ["cholelithiasis"],
    "pancreatitis": ["inflamed pancreas"],
    "gastritis": ["stomach inflammation"],
    "peptic ulcer": ["stomach sore"],
    "ibs": ["irritable bowel syndrome"],
    "crohn's disease": ["bowel inflammation"],
    "ulcerative colitis": ["colon sores"],
    "celiac disease": ["gluten intolerance"],
    "diverticulitis": ["colon pouches"],
    "appendicitis": ["right side pain"],
    "peritonitis": ["abdominal lining inflammation"],
    "kidney failure": ["renal failure"],
    "kidney stones": ["renal calculi"],
    "uti": ["urinary infection"],
    "cystitis": ["bladder infection"],
    "nephritis": ["kidney inflammation"],
    "enlarged prostate": ["bph"],
    "prostate cancer": ["prostate tumor"],
    "erectile dysfunction": ["impotence"],
    "premature ejaculation": ["early finish"],
    "low libido": ["low sex drive"],
    "infertility": ["sterility"],
    "pcos": ["ovarian cysts"],
    "endometriosis": ["uterine growth outside"],
    "fibroids": ["uterine tumors"],
    "menopause": ["hot flashes"],
    "pms": ["premenstrual syndrome"],
    "vaginitis": ["vaginal inflammation"],
    "cervical cancer": ["cervix tumor"],
    "breast cancer": ["breast tumor"],
    "anemia": ["low blood count"],
    "leukemia": ["blood cancer"],
    "lymphoma": ["lymph node cancer"],
    "hemophilia": ["bleeding disorder"],
    "thrombosis": ["blood clot"],
    "varicose veins": ["twisted veins"],
    "hypertension": ["high bp"],
    "hypotension": ["low bp"],
    "atherosclerosis": ["clogged arteries"],
    "angina": ["chest pain"],
    "heart attack": ["mi"],
    "heart failure": ["chf"],
    "arrhythmia": ["irregular heart beat"],
    "murmur": ["heart sound"],
    "pericarditis": ["heart lining inflammation"],
    "stroke": ["brain attack"],
    "migraine": ["severe head pain"],
    "vertigo": ["dizziness"],
    "epilepsy": ["seizures"],
    "parkinson's": ["tremors"],
    "alzheimer's": ["dementia"],
    "multiple sclerosis": ["ms"],
    "als": ["lou gehrig's disease"],
    "huntington's disease": ["brain decay"],
    "meningitis": ["brain lining infection"],
    "encephalitis": ["brain infection"],
    "neuropathy": ["nerve damage"],
    "neuralgia": ["nerve pain"],
    "sciatica": ["leg pain"],
    "cerebral palsy": ["motor disability"],
    "autism": ["developmental disorder"],
    "adhd": ["hyperactivity"],
    "depression": ["melancholy"],
    "anxiety": ["nervousness"],
    "bipolar disorder": ["mood swings"],
    "schizophrenia": ["delusions"],
    "ocd": ["obsessions"],
    "ptsd": ["trauma"],
    "anorexia": ["starvation"],
    "bulimia": ["purging"],
    "insomnia": ["sleeplessness"],
    "sleep apnea": ["snoring"],
    "narcolepsy": ["sleep attacks"],
    "macular degeneration": ["vision loss"],
    "glaucoma": ["eye pressure"],
    "cataract": ["cloudy lens"],
    "retinal detachment": ["eye emergency"],
    "conjunctivitis": ["pink eye"],
    "stye": ["eyelid bump"],
    "tinnitus": ["ringing in ears"],
    "otitis": ["ear infection"],
    "hearing loss": ["deafness"],
    "labyrinthitis": ["balance problem"],
    "rhinitis": ["hay fever"],
    "sinusitis": ["sinus infection"],
    "tonsillitis": ["throat infection"],
    "laryngitis": ["voice loss"],
    "bronchitis": ["chest cold"],
    "asthma": ["wheezing"],
    "pneumonia": ["lung infection"],
    "emphysema": ["copd"],
    "tuberculosis": ["tb"],
    "lung cancer": ["lung tumor"],
    "cystic fibrosis": ["mucus disease"],
    "sleepwalking": ["somnambulism"],
    "night terrors": ["sleep fear"],
    "eczema": ["dermatitis"],
    "psoriasis": ["scaly skin"],
    "hives": ["urticaria"],
    "acne": ["pimples"],
    "rosacea": ["red skin"],
    "vitiligo": ["white patches"],
    "alopecia": ["hair loss"],
    "dandruff": ["flaky scalp"],
    "scabies": ["mites"],
    "lice": ["head parasites"],
    "warts": ["hpv"],
    "ringworm": ["fungal infection"],
    "athlete's foot": ["foot fungus"],
    "nail fungus": ["onychomycosis"],
    "poison ivy": ["plant rash"],
    "sunburn": ["sun damage"],
    "heatstroke": ["overheating"],
    "hypothermia": ["freezing"],
    "dehydration": ["thirst"],
    "obesity": ["overweight"],
    "diabetes": ["high sugar"],
    "thyroid": ["hormone problem"],
    "cushing's syndrome": ["cortisol excess"],
    "addison's disease": ["adrenal failure"],
    "acromegaly": ["growth hormone excess"],
    "gigantism": ["excessive growth"],
    "dwarfism": ["short stature"],
    "osteoporosis": ["weak bones"],
    "rickets": ["soft bones"],
    "scurvy": ["vitamin c deficiency"],
    "beriberi": ["vitamin b1 deficiency"],
    "pellagra": ["vitamin b3 deficiency"],
    "night blindness": ["vitamin a deficiency"],
    "goiter": ["iodine deficiency"],
    "iron deficiency": ["anemia"],
    "hypoglycemia": ["low sugar"],
    "hyperglycemia": ["high sugar"],
    "lactose intolerance": ["milk allergy"],
    "food poisoning": ["contaminated food"],
    "sepsis": ["blood poisoning"],
    "shock": ["low blood flow"],
    "anaphylaxis": ["severe allergy"],
    "poisoning": ["toxic substance"],
    "overdose": ["drug excess"],
    "burn": ["scald"],
    "fracture": ["broken bone"],
    "dislocation": ["joint pop"],
    "sprain": ["ligament pull"],
    "strain": ["muscle pull"],
    "bruise": ["contusion"],
    "wound": ["cut"],
    "bite": ["insect sting", "animal bite"],
    "scleroderma": ["hardened skin"],
    "back pain": ["lumbago", "slipped disc"],
    "neck pain": ["cervical pain"],
    "shoulder pain": ["frozen shoulder"],
    "tennis elbow": ["elbow tendonitis"],
    "carpal tunnel": ["wrist nerve compression"],
    "bursitis": ["joint fluid inflammation"],
    "sprain": ["ligament tear"],
    "strain": ["muscle pull"],
    "fracture": ["broken bone"],
    "dislocation": ["joint out of place"],
    "scoliosis": ["curved spine"],
    "kyphosis": ["hunchback"],
    "bunions": ["toe deformity"],
    "flat feet": ["fallen arches"],
    "plantar fasciitis": ["heel pain"],
    "muscular dystrophy": ["muscle wasting"],
    "myasthenia gravis": ["muscle weakness"],
    "hernia": ["protrusion"],
    "cancer": ["malignancy", "tumor"],
    "diabetes": ["high blood sugar"],
    "hypoglycemia": ["low blood sugar"],
    "thyroid": ["goiter", "hypothyroid", "hyperthyroid"],
    "cushing's syndrome": ["high cortisol"],
    "addison's disease": ["low cortisol"],
    "gigantism": ["excess growth hormone"],
    "dwarfism": ["lack of growth hormone"],
    "measles": ["morbilli"],
    "mumps": ["epidemic parotitis"],
    "rubella": ["german measles"],
    "chickenpox": ["varicella"],
    "smallpox": ["variola"],
    "polio": ["poliomyelitis"],
    "tetanus": ["lockjaw"],
    "diphtheria": ["throat membrane"],
    "pertussis": ["whooping cough"],
    "typhoid": ["enteric fever"],
    "cholera": ["rice water stools"],
    "malaria": ["mosquito fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint fever"],
    "zika": ["microcephaly risk"],
    "ebola": ["hemorrhagic fever"],
    "anthrax": ["biological hazard"],
    "rabies": ["hydrophobia"],
    "leprosy": ["hansen's disease"],
    "syphilis": ["chancre"],
    "gonorrhea": ["the clap"],
    "chlamydia": ["silent std"],
    "herpes": ["cold sores", "genital sores"],
    "hpv": ["genital warts"],
    "trichomoniasis": ["parasitic std"],
    "mononucleosis": ["mono", "kissing disease"],
    "lyme disease": ["tick bite fever"],
    "rocky mountain spotted fever": ["tick fever"],
    "sepsis": ["blood poisoning"],
    "gangrene": ["tissue death"],
    "edema": ["swelling", "water retention"],
    "fever": ["pyrexia", "high temperature"],
    "chills": ["shivering"],
    "sweating": ["diaphoresis"],
    "fatigue": ["tiredness", "exhaustion"],
    "weakness": ["asthenia"],
    "pain": ["ache", "soreness"],
    "inflammation": ["swelling", "redness"],
    "itching": ["pruritus"],
    "rash": ["eruption"],
    "nausea": ["feeling like vomiting"],
    "vomiting": ["emesis"],
    "dizziness": ["lightheadedness"],
    "fainting": ["syncope"],
    "seizures": ["convulsions"],
    "tremors": ["shaking"],
    "paralysis": ["palsy"],
    "numbness": ["paresthesia"],
    "tingling": ["pins and needles"],
    "bleeding": ["hemorrhage"],
    "bruising": ["ecchymosis"],
    "lumps": ["bumps", "masses"],
    "sores": ["ulcers"],
    "wounds": ["cuts", "lacerations"],
    "burns": ["scalds"],
    "scars": ["cicatrix"],
    "deformity": ["malformation"],
    "allergy": ["hypersensitivity"],
    "anaphylaxis": ["severe allergic reaction"],
    "shock": ["low blood flow"],
    "dehydration": ["fluid loss"],
    "malnutrition": ["poor diet"],
    "obesity": ["excess fat"],
    "poisoning": ["intoxication"],
    "overdose": ["drug toxicity"],
    "injury": ["trauma"],
    "accident": ["mishap"],
    "insomnia": ["sleeplessness", "sleep disorder", "can't sleep"],
    "snoring": ["sleep apnea", "noisy breathing during sleep"],
    "nightmares": ["bad dreams", "sleep terror"],
    "sleep walking": ["somnambulism"],
    "restless leg syndrome": ["rls", "leg jitters at night"],
    "excessive sweating": ["hyperhidrosis"],
    "heat rash": ["prickly heat", "miliaria"],
    "chickenpox scars": ["pockmarks"],
    "scabies": ["itchy mites"],
    "ringworm": ["fungal circle on skin"],
    "athlete's foot": ["tinea pedis", "foot fungus"],
    "jock itch": ["groin fungus"],
    "nail biting": ["onychophagia"],
    "hangnail": ["torn cuticle"],
    "ingrown nail": ["onychocryptosis"],
    "callus": ["hard skin", "corns"],
    "blisters": ["friction bubbles"],
    "sunburn": ["uv damage", "red skin from sun"],
    "frostbite": ["cold injury"],
    "hypothermia": ["low body temperature"],
    "dehydration": ["lack of water", "thirst"],
    "scurvy": ["vitamin c deficiency"],
    "rickets": ["vitamin d deficiency"],
    "beriberi": ["vitamin b1 deficiency"],
    "pellagra": ["vitamin b3 deficiency"],
    "night blindness": ["vitamin a deficiency"],
    "goiter": ["swollen neck", "iodine deficiency"],
    "anorexia": ["eating disorder", "loss of appetite"],
    "bulimia": ["binge eating", "purging"],
    "food poisoning": ["stomach flu", "contaminated food"],
    "indigestion": ["dyspepsia", "upset stomach"],
    "flatulence": ["gas", "bloating", "farting"],
    "belching": ["burping"],
    "heartburn": ["acid reflux", "chest burning"],
    "hiccups": ["singultus"],
    "colic": ["baby crying from gas"],
    "diarrhea": ["loose stools", "dysentery"],
    "constipation": ["hard stools", "difficulty pooping"],
    "piles": ["hemorrhoids", "anal itching"],
    "fissure": ["anal tear"],
    "fistula": ["abnormal passage"],
    "hernia": ["bulge in abdomen", "rupture"],
    "appendicitis": ["right side stomach pain"],
    "peritonitis": ["abdominal lining inflammation"],
    "jaundice": ["yellow skin", "liver yellowing"],
    "hepatitis": ["liver inflammation"],
    "cirrhosis": ["liver scarring"],
    "fatty liver": ["hepatic steatosis"],
    "gallstones": ["cholelithiasis"],
    "kidney stones": ["nephrolithiasis", "renal stones"],
    "uti": ["bladder infection", "painful pee"],
    "cystitis": ["inflamed bladder"],
    "urethritis": ["inflamed urethra"],
    "prostatitis": ["inflamed prostate"],
    "enlarged prostate": ["bph"],
    "erectile dysfunction": ["impotence"],
    "premature ejaculation": ["early finish"],
    "low sperm count": ["oligospermia"],
    "infertility": ["unable to conceive"],
    "menstrual cramps": ["dysmenorrhea", "period pain"],
    "heavy periods": ["menorrhagia"],
    "irregular periods": ["menstrual irregularity"],
    "pcos": ["polycystic ovary syndrome"],
    "endometriosis": ["uterine lining growth outside"],
    "fibroids": ["uterine tumors"],
    "vaginal discharge": ["leucorrhea"],
    "yeast infection": ["vaginal thrush"],
    "menopause": ["end of periods"],
    "morning sickness": ["nausea in pregnancy"],
    "postpartum depression": ["baby blues"],
    "mastitis": ["breast infection"],
    "breast lumps": ["fibroadenoma"],
    "ovarian cysts": ["fluid sacs on ovary"],
    "pelvic inflammatory disease": ["pid"],
    "stds": ["venereal disease", "syphilis", "gonorrhea", "chlamydia"],
    "hiv": ["human immunodeficiency virus", "aids"],
    "common cold": ["coryza", "runny nose"],
    "flu": ["influenza", "viral fever"],
    "sinusitis": ["sinus infection", "nasal congestion"],
    "tonsillitis": ["swollen tonsils", "throat pain"],
    "laryngitis": ["loss of voice", "hoarseness"],
    "pharyngitis": ["sore throat"],
    "bronchitis": ["chest congestion"],
    "asthma": ["wheezing", "shortness of breath"],
    "pneumonia": ["lung infection"],
    "tuberculosis": ["consumption", "chronic cough with blood"],
    "emphysema": ["copd", "damaged air sacs"],
    "pleurisy": ["lung lining inflammation"],
    "high blood pressure": ["hypertension"],
    "low blood pressure": ["hypotension"],
    "anemia": ["low iron", "pale skin"],
    "leukemia": ["blood cancer"],
    "hemophilia": ["bleeding disorder"],
    "varicose veins": ["twisted veins"],
    "thrombosis": ["blood clot"],
    "atherosclerosis": ["hardened arteries"],
    "angina": ["chest pain from heart"],
    "heart attack": ["myocardial infarction"],
    "heart failure": ["congestive heart failure"],
    "arrhythmia": ["irregular heartbeat"],
    "palpitations": ["racing heart"],
    "murmur": ["abnormal heart sound"],
    "stroke": ["brain attack", "paralysis"],
    "migraine": ["severe headache"],
    "tension headache": ["stress headache"],
    "cluster headache": ["eye pain headache"],
    "vertigo": ["dizziness", "spinning head"],
    "epilepsy": ["seizures", "fits"],
    "parkinson's": ["tremors", "shaking hands"],
    "alzheimer's": ["dementia", "memory loss"],
    "multiple sclerosis": ["ms", "nerve damage"],
    "meningitis": ["brain lining inflammation"],
    "encephalitis": ["brain inflammation"],
    "neuralgia": ["nerve pain"],
    "sciatica": ["leg nerve pain"],
    "neuropathy": ["tingling in hands/feet"],
    "cerebral palsy": ["motor disability"],
    "autism": ["developmental disorder"],
    "adhd": ["hyperactivity", "lack of focus"],
    "dyslexia": ["reading difficulty"],
    "depression": ["sadness", "low mood"],
    "anxiety": ["panic attacks", "worry"],
    "bipolar disorder": ["manic depression"],
    "schizophrenia": ["hallucinations", "delusions"],
    "ocd": ["obsessive compulsive disorder"],
    "ptsd": ["trauma stress"],
    "phobias": ["extreme fears"],
    "narcolepsy": ["sudden sleep"],
    "sleep apnea": ["breathing stops in sleep"],
    "conjunctivitis": ["pink eye"],
    "stye": ["eyelid bump"],
    "cataract": ["cloudy lens"],
    "glaucoma": ["high eye pressure"],
    "macular degeneration": ["loss of central vision"],
    "color blindness": ["cannot see colors"],
    "astigmatism": ["blurred vision"],
    "myopia": ["nearsightedness"],
    "hyperopia": ["farsightedness"],
    "strabismus": ["crossed eyes"],
    "tinnitus": ["ringing in ears"],
    "otitis media": ["ear infection"],
    "earwax buildup": ["blocked ears"],
    "hearing loss": ["deafness"],
    "labyrinthitis": ["inner ear balance problem"],
    "rhinitis": ["hay fever", "allergic sneezing"],
    "nosebleed": ["epistaxis"],
    "bad breath": ["halitosis"],
    "toothache": ["dental pain"],
    "gum disease": ["gingivitis", "periodontitis"],
    "cavities": ["tooth decay"],
    "mouth ulcers": ["canker sores"],
    "thrush": ["oral yeast"],
    "dry mouth": ["xerostomia"],
    "tmj": ["jaw pain"],
    "acne": ["pimples", "zits"],
    "eczema": ["dermatitis", "dry itchy skin"],
    "psoriasis": ["scaly skin patches"],
    "hives": ["urticaria", "itchy welts"],
    "rosacea": ["red face"],
    "vitiligo": ["white skin patches"],
    "melasma": ["brown skin spots"],
    "alopecia": ["hair loss", "baldness"],
    "dandruff": ["flaky scalp"],
    "lice": ["head parasites"],
    "warts": ["hpv bumps"],
    "moles": ["skin spots", "nevus"],
    "skin cancer": ["melanoma", "basal cell carcinoma"],
    "arthritis": ["joint inflammation"],
    "osteoarthritis": ["joint wear and tear"],
    "rheumatoid arthritis": ["autoimmune joint pain"],
    "gout": ["uric acid in joints"],
    "osteoporosis": ["brittle bones"],
    "rickets": ["soft bones"],
    "fibromyalgia": ["widespread muscle pain"],
    "lupus": ["autoimmune disease"],
    "scleroderma": ["hardened skin"],
    "back pain": ["lumbago", "slipped disc"],
    "neck pain": ["cervical pain"],
    "shoulder pain": ["frozen shoulder"],
    "tennis elbow": ["elbow tendonitis"],
    "carpal tunnel": ["wrist nerve compression"],
    "bursitis": ["joint fluid inflammation"],
    "sprain": ["ligament tear"],
    "strain": ["muscle pull"],
    "fracture": ["broken bone"],
    "dislocation": ["joint out of place"],
    "scoliosis": ["curved spine"],
    "kyphosis": ["hunchback"],
    "bunions": ["toe deformity"],
    "flat feet": ["fallen arches"],
    "plantar fasciitis": ["heel pain"],
    "muscular dystrophy": ["muscle wasting"],
    "myasthenia gravis": ["muscle weakness"],
    "cancer": ["malignancy", "tumor"],
    "diabetes": ["high blood sugar"],
    "hypoglycemia": ["low blood sugar"],
    "thyroid": ["goiter", "hypothyroid", "hyperthyroid"],
    "cushing's syndrome": ["high cortisol"],
    "addison's disease": ["low cortisol"],
    "gigantism": ["excess growth hormone"],
    "dwarfism": ["lack of growth hormone"],
    "measles": ["morbilli"],
    "mumps": ["epidemic parotitis"],
    "rubella": ["german measles"],
    "chickenpox": ["varicella"],
    "smallpox": ["variola"],
    "polio": ["poliomyelitis"],
    "tetanus": ["lockjaw"],
    "diphtheria": ["throat membrane"],
    "pertussis": ["whooping cough"],
    "typhoid": ["enteric fever"],
    "cholera": ["rice water stools"],
    "malaria": ["mosquito fever"],
    "dengue": ["breakbone fever"],
    "chikungunya": ["joint fever"],
    "zika": ["microcephaly risk"],
    "ebola": ["hemorrhagic fever"],
    "anthrax": ["biological hazard"],
    "rabies": ["hydrophobia"],
    "leprosy": ["hansen's disease"],
    "syphilis": ["chancre"],
    "gonorrhea": ["the clap"],
    "chlamydia": ["silent std"],
    "herpes": ["cold sores", "genital sores"],
    "hpv": ["genital warts"],
    "trichomoniasis": ["parasitic std"],
    "mononucleosis": ["mono", "kissing disease"],
    "lyme disease": ["tick bite fever"],
    "rocky mountain spotted fever": ["tick fever"],
    "sepsis": ["blood poisoning"],
    "gangrene": ["tissue death"],
    "edema": ["swelling", "water retention"],
    "fever": ["pyrexia", "high temperature"],
    "chills": ["shivering"],
    "sweating": ["diaphoresis"],
    "fatigue": ["tiredness", "exhaustion"],
    "weakness": ["asthenia"],
    "pain": ["ache", "soreness"],
    "inflammation": ["swelling", "redness"],
    "itching": ["pruritus"],
    "rash": ["eruption"],
    "nausea": ["feeling like vomiting"],
    "vomiting": ["emesis"],
    "dizziness": ["lightheadedness"],
    "fainting": ["syncope"],
    "seizures": ["convulsions"],
    "tremors": ["shaking"],
    "paralysis": ["palsy"],
    "numbness": ["paresthesia"],
    "tingling": ["pins and needles"],
    "bleeding": ["hemorrhage"],
    "bruising": ["ecchymosis"],
    "lumps": ["bumps", "masses"],
    "sores": ["ulcers"],
    "wounds": ["cuts", "lacerations"],
    "burns": ["scalds"],
    "scars": ["cicatrix"],
    "deformity": ["malformation"],
    "allergy": ["hypersensitivity"],
    "anaphylaxis": ["severe allergic reaction"],
    "shock": ["low blood flow"],
    "malnutrition": ["poor diet"],
    "poisoning": ["intoxication"],
    "overdose": ["drug toxicity"],
    "injury": ["trauma"],
    "accident": ["mishap"],
}

# Specific herbal suggestions for fallback (Structured for easy parsing)
FALLBACK_REMEDIES = {
    "accident": {"plants": ["Turmeric", "Arnica", "Ginger"], "rec": "Emergency! Seek medical help immediately"},
    "acidity": {"plants": ["Fennel (Saunf)", "Aloe Vera"], "rec": "Drink or chew Fennel or Aloe Vera"},
    "acne": {"plants": ["Neem", "Turmeric", "Aloe Vera"], "rec": "Apply paste of Neem or Aloe Vera"},
    "addison's disease": {"plants": ["Ashwagandha", "Licorice", "Ginger"], "rec": "Take Ashwagandha to support adrenal health"},
    "adhd": {"plants": ["Brahmi", "Shankhpushpi", "Ashwagandha"], "rec": "Take Brahmi or Shankhpushpi for focus"},
    "allergy": {"plants": ["Turmeric", "Tulsi", "Neem"], "rec": "Drink Tulsi tea or take Turmeric daily"},
    "alopecia": {"plants": ["Bhringraj", "Amla", "Neem"], "rec": "Apply Bhringraj oil or Amla paste to the scalp"},
    "alzheimer": {"plants": ["Brahmi", "Shankhpushpi", "Turmeric"], "rec": "Take Brahmi or Shankhpushpi to support brain health"},
    "alzheimer's": {"plants": ["Brahmi", "Shankhpushpi", "Turmeric"], "rec": "Take Brahmi or Shankhpushpi daily"},
    "anaphylaxis": {"plants": ["Turmeric", "Tulsi", "Neem"], "rec": "Emergency! Seek medical help immediately"},
    "anemia": {"plants": ["Amla", "Beetroot", "Spinach"], "rec": "Consume Amla juice or Beetroot juice daily"},
    "angina": {"plants": ["Arjuna", "Garlic", "Ginger"], "rec": "Seek medical help; drink Arjuna bark decoction"},
    "anorexia": {"plants": ["Ginger", "Black Pepper", "Lemon"], "rec": "Chew Ginger with Lemon before meals"},
    "anthrax": {"plants": ["Turmeric", "Garlic", "Neem"], "rec": "Emergency! Seek medical help immediately"},
    "anxiety": {"plants": ["Ashwagandha", "Brahmi", "Chamomile"], "rec": "Drink Chamomile tea or take Ashwagandha"},
    "appendicitis": {"plants": ["Ginger", "Garlic", "Fenugreek"], "rec": "Seek immediate medical help; Ginger may help nausea"},
    "appetite": {"plants": ["Ginger", "Black Pepper", "Lemon"], "rec": "Chew Ginger with Lemon before meals"},
    "arrhythmia": {"plants": ["Arjuna", "Ashwagandha", "Brahmi"], "rec": "Drink Arjuna decoction under guidance"},
    "arthritis": {"plants": ["Nirgundi", "Shallaki", "Turmeric"], "rec": "Massage with Nirgundi oil and take Turmeric"},
    "asthma": {"plants": ["Ginger", "Tulsi", "Adulsa"], "rec": "Drink decoction of Ginger, Tulsi or Adulsa"},
    "astigmatism": {"plants": ["Amla", "Triphala", "Cucumber"], "rec": "Wash eyes with Triphala water and consume Amla"},
    "atherosclerosis": {"plants": ["Garlic", "Arjuna", "Guggul"], "rec": "Eat raw Garlic or drink Arjuna tea"},
    "athlete's foot": {"plants": ["Tea Tree oil", "Neem", "Garlic"], "rec": "Soak feet in Neem water or apply Tea Tree oil"},
    "autism": {"plants": ["Brahmi", "Shankhpushpi", "Ashwagandha"], "rec": "Use Brahmi to support cognitive health"},
    "back pain": {"plants": ["Eucalyptus", "Ashwagandha", "Ginger"], "rec": "Apply Eucalyptus oil or drink Ginger tea"},
    "bad breath": {"plants": ["Fennel", "Cardamom", "Clove"], "rec": "Chew Fennel seeds or Cardamom after meals"},
    "bee sting": {"plants": ["Baking Soda", "Honey", "Basil"], "rec": "Apply Honey or crushed Basil leaves"},
    "belching": {"plants": ["Ginger", "Mint", "Fennel"], "rec": "Chew Fennel seeds or drink Mint tea"},
    "beriberi": {"plants": ["Brown Rice", "Lentils", "Sunflower seeds"], "rec": "Consume unpolished Rice and Lentils"},
    "bipolar disorder": {"plants": ["Ashwagandha", "Brahmi", "Jatamansi"], "rec": "Consult a psychiatrist; Brahmi helps stabilize mood"},
    "bladder infection": {"plants": ["Cranberry", "Coriander", "Punarnava"], "rec": "Drink Cranberry juice or Coriander water"},
    "bleeding": {"plants": ["Amla", "Turmeric", "Durva grass"], "rec": "Emergency! Seek medical help immediately"},
    "blister": {"plants": ["Aloe Vera", "Honey", "Tea Tree oil"], "rec": "Apply Aloe Vera gel gently"},
    "blisters": {"plants": ["Aloe Vera", "Honey", "Tea Tree oil"], "rec": "Apply Aloe Vera gel or Honey gently"},
    "blood pressure": {"plants": ["Garlic", "Hibiscus"], "rec": "Drink or chew Garlic or Hibiscus"},
    "blood purification": {"plants": ["Neem", "Manjistha", "Giloy"], "rec": "Drink decoction of Neem or Manjistha"},
    "bloody stools": {"plants": ["Pomegranate peel", "Aloe Vera", "Buttermilk"], "rec": "Drink Pomegranate peel decoction; consult doctor"},
    "body heat": {"plants": ["Sandalwood", "Rose water", "Coriander"], "rec": "Apply Sandalwood paste or drink Coriander water"},
    "body odor": {"plants": ["Neem", "Sandalwood", "Lemon"], "rec": "Use Neem water for bathing or apply Sandalwood paste"},
    "boils": {"plants": ["Turmeric", "Neem", "Onion"], "rec": "Apply Turmeric and Neem paste to the boil"},
    "brain fog": {"plants": ["Brahmi", "Shankhpushpi", "Gotu Kola"], "rec": "Consume Brahmi or Shankhpushpi regularly"},
    "breast lumps": {"plants": ["Kanchanar Guggul", "Turmeric", "Garlic"], "rec": "Seek medical diagnosis; Kanchanar Guggul may help"},
    "brittle nails": {"plants": ["Coconut oil", "Almond oil", "Horsetail"], "rec": "Massage nails with warm Coconut oil"},
    "bronchitis": {"plants": ["Ginger", "Tulsi", "Black Pepper"], "rec": "Drink decoction of Ginger, Tulsi and Black Pepper"},
    "bruise": {"plants": ["Arnica", "Turmeric", "Aloe Vera"], "rec": "Apply warm Turmeric paste or Arnica gel"},
    "bruising": {"plants": ["Arnica", "Turmeric", "Aloe Vera"], "rec": "Apply warm Turmeric paste or Arnica gel"},
    "bulimia": {"plants": ["Ashwagandha", "Brahmi", "Chamomile"], "rec": "Consume Ashwagandha or Brahmi to reduce stress"},
    "bunions": {"plants": ["Turmeric", "Ginger", "Epsom Salt"], "rec": "Soak feet in Epsom Salt water"},
    "burn": {"plants": ["Aloe Vera", "Honey"], "rec": "Apply paste of Aloe Vera or Honey"},
    "burns": {"plants": ["Aloe Vera", "Honey", "Coconut oil"], "rec": "Apply Aloe Vera gel or Honey to the burn"},
    "bursitis": {"plants": ["Turmeric", "Ginger", "Shallaki"], "rec": "Take Turmeric or Ginger to reduce inflammation"},
    "callus": {"plants": ["Aloe Vera", "Pineapple", "Papaya"], "rec": "Apply Aloe Vera gel or fresh Papaya pulp"},
    "cancer": {"plants": ["Turmeric", "Green Tea", "Wheatgrass"], "rec": "Consult an oncologist; Turmeric supports overall health"},
    "carpal tunnel": {"plants": ["Turmeric", "Ginger", "Castor oil"], "rec": "Massage with Castor oil and take Turmeric"},
    "cataract": {"plants": ["Triphala", "Amla", "Bilberry"], "rec": "Wash eyes with Triphala water and consume Amla"},
    "cavities": {"plants": ["Clove", "Neem", "Turmeric"], "rec": "Apply Clove oil to the cavity"},
    "cerebral palsy": {"plants": ["Brahmi", "Ashwagandha", "Shankhpushpi"], "rec": "Use Brahmi and Ashwagandha to support nerve function"},
    "chapped lips": {"plants": ["Honey", "Ghee", "Aloe Vera"], "rec": "Apply Honey or Ghee on lips"},
    "chickenpox": {"plants": ["Neem", "Aloe Vera", "Oatmeal"], "rec": "Use Neem leaves in bath water and apply Aloe Vera"},
    "chickenpox scars": {"plants": ["Aloe Vera", "Honey", "Coconut oil"], "rec": "Massage with Coconut oil or apply Aloe Vera gel"},
    "chikungunya": {"plants": ["Giloy", "Turmeric", "Ginger"], "rec": "Drink Giloy juice and use Ginger for joint pain"},
    "chills": {"plants": ["Ginger", "Cinnamon", "Tulsi"], "rec": "Drink warm Ginger or Cinnamon tea"},
    "chlamydia": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Seek medical treatment; Neem and Turmeric support immunity"},
    "cholera": {"plants": ["Ginger", "Lemon", "Mint"], "rec": "Drink Ginger-Mint tea with a pinch of salt"},
    "cholesterol": {"plants": ["Garlic", "Arjuna", "Guggul"], "rec": "Eat raw Garlic or drink Arjuna tea"},
    "chronic fatigue": {"plants": ["Ashwagandha", "Shatavari", "Ginseng"], "rec": "Take Ashwagandha with warm milk"},
    "cirrhosis": {"plants": ["Milk Thistle", "Bhumi Amla", "Turmeric"], "rec": "Take Milk Thistle or Bhumi Amla under guidance"},
    "cluster headache": {"plants": ["Ginger", "Peppermint", "Cayenne"], "rec": "Apply Peppermint oil to temples"},
    "cold": {"plants": ["Ginger", "Tulsi", "Black Pepper"], "rec": "Drink decoction of Ginger, Tulsi or Black Pepper"},
    "colic": {"plants": ["Hing (Asafoetida)", "Fennel", "Dill oil"], "rec": "Apply Hing paste around the navel"},
    "color blindness": {"plants": ["Amla", "Spinach", "Carrot"], "rec": "Include Vitamin A rich foods like Amla and Carrot"},
    "common cold": {"plants": ["Ginger", "Tulsi", "Black Pepper"], "rec": "Drink Ginger-Tulsi tea"},
    "conjunctivitis": {"plants": ["Rose water", "Honey", "Triphala"], "rec": "Use pure Rose water as eye drops"},
    "constipation": {"plants": ["Triphala", "Psyllium husk", "Flaxseed"], "rec": "Take Triphala powder with warm water at night"},
    "cough": {"plants": ["Honey", "Turmeric", "Licorice (Mulethi)"], "rec": "Drink or paste of Honey, Turmeric or Licorice"},
    "cracked heels": {"plants": ["Aloe Vera", "Sesame oil", "Neem"], "rec": "Apply Sesame oil or Aloe Vera gel before sleeping"},
    "cushing's syndrome": {"plants": ["Ashwagandha", "Holy Basil", "Turmeric"], "rec": "Take Ashwagandha to help balance cortisol"},
    "cystitis": {"plants": ["Coriander", "Sandalwood", "Punarnava"], "rec": "Drink Coriander water or Punarnava decoction"},
    "dandruff": {"plants": ["Neem", "Lemon", "Aloe Vera"], "rec": "Apply Neem paste or Lemon juice to the scalp"},
    "dark circles": {"plants": ["Cucumber", "Potato", "Almond oil"], "rec": "Apply Cucumber slices or Almond oil"},
    "dark spots": {"plants": ["Lemon juice", "Aloe Vera", "Potato juice"], "rec": "Apply Lemon juice or Aloe Vera gel"},
    "deformity": {"plants": ["Ashwagandha", "Shallaki", "Bala"], "rec": "Consult a doctor; Ashwagandha supports bone/muscle health"},
    "dehydration": {"plants": ["Coconut water", "Lemon", "Pomegranate juice"], "rec": "Drink Coconut water or Lemon water with a pinch of salt"},
    "dengue": {"plants": ["Papaya leaves", "Giloy", "Kiwi"], "rec": "Consume Papaya leaf juice to boost platelets"},
    "depression": {"plants": ["Ashwagandha", "Brahmi", "Saffron"], "rec": "Take Ashwagandha or Saffron with milk"},
    "diabetes": {"plants": ["Bitter Gourd", "Jamun", "Fenugreek"], "rec": "Drink Bitter Gourd juice or Jamun seed powder"},
    "diarrhea": {"plants": ["Ginger", "Pomegranate", "Buttermilk"], "rec": "Drink Buttermilk or Pomegranate juice"},
    "digestion": {"plants": ["Peppermint", "Ginger"], "rec": "Drink or chew Peppermint or Ginger"},
    "diphtheria": {"plants": ["Turmeric", "Garlic", "Licorice"], "rec": "Emergency! Seek medical help immediately"},
    "dislocation": {"plants": ["Turmeric", "Ginger", "Shallaki"], "rec": "Seek medical help; use Turmeric to reduce swelling"},
    "dizziness": {"plants": ["Ginger", "Amla", "Ginkgo Biloba"], "rec": "Chew Ginger or drink Amla juice"},
    "dry mouth": {"plants": ["Aloe Vera", "Ginger", "Fennel"], "rec": "Sip Aloe Vera juice or chew Fennel"},
    "dry skin": {"plants": ["Honey", "Aloe Vera", "Almond oil"], "rec": "Apply Honey or massage with Almond oil"},
    "dwarfism": {"plants": ["Ashwagandha", "Shatavari", "Bala"], "rec": "Take Ashwagandha or Shatavari to support growth"},
    "dyslexia": {"plants": ["Brahmi", "Shankhpushpi", "Gotu Kola"], "rec": "Use Brahmi to support brain development"},
    "ear pain": {"plants": ["Garlic oil", "Neem oil", "Ginger juice"], "rec": "Warm Garlic oil and use as ear drops"},
    "ear wax": {"plants": ["Sesame oil", "Mustard oil", "Garlic"], "rec": "Warm Sesame oil and use 1-2 drops"},
    "earwax buildup": {"plants": ["Sesame oil", "Mustard oil", "Garlic"], "rec": "Warm Sesame oil and use 1-2 drops"},
    "ebola": {"plants": ["Turmeric", "Garlic", "Giloy"], "rec": "Emergency! Seek medical help immediately"},
    "eczema": {"plants": ["Aloe Vera", "Coconut oil", "Neem"], "rec": "Apply Aloe Vera or Neem oil"},
    "edema": {"plants": ["Punarnava", "Gokshura", "Coriander"], "rec": "Drink Punarnava decoction or Coriander water"},
    "emphysema": {"plants": ["Ginger", "Tulsi", "Turmeric"], "rec": "Include Turmeric and Ginger to reduce inflammation"},
    "encephalitis": {"plants": ["Brahmi", "Turmeric", "Garlic"], "rec": "Emergency! Seek medical help immediately"},
    "endometriosis": {"plants": ["Turmeric", "Ginger", "Ashwagandha"], "rec": "Include Turmeric and Ginger in your diet"},
    "enlarged prostate": {"plants": ["Pumpkin seeds", "Gokshura", "Varuna"], "rec": "Eat Pumpkin seeds or take Varuna decoction"},
    "epilepsy": {"plants": ["Brahmi", "Shankhpushpi", "Vacha"], "rec": "Consult a neurologist; Brahmi supports brain health"},
    "erectile dysfunction": {"plants": ["Ashwagandha", "Gokshura", "Safed Musli"], "rec": "Take Ashwagandha or Safed Musli with milk"},
    "excessive sweating": {"plants": ["Sandalwood", "Sage", "Witch Hazel"], "rec": "Apply Sandalwood paste or drink Sage tea"},
    "eye strain": {"plants": ["Cucumber", "Rose water"], "rec": "Apply as pads of Cucumber or Rose water"},
    "fainting": {"plants": ["Ashwagandha", "Saffron", "Rose water"], "rec": "Seek medical diagnosis; Ashwagandha supports vitality"},
    "fatigue": {"plants": ["Ashwagandha", "Shatavari", "Ginseng"], "rec": "Take Ashwagandha with warm milk"},
    "fatty liver": {"plants": ["Amla", "Turmeric", "Lemon"], "rec": "Consume Amla juice daily"},
    "fever": {"plants": ["Giloy", "Tulsi", "Ginger"], "rec": "Drink Giloy or Tulsi decoction"},
    "fibroids": {"plants": ["Kanchanar Guggul", "Turmeric", "Garlic"], "rec": "Take Kanchanar Guggul under guidance"},
    "fibromyalgia": {"plants": ["Turmeric", "Ginger", "Ashwagandha"], "rec": "Take Ashwagandha to reduce muscle pain"},
    "fissure": {"plants": ["Aloe Vera", "Sesame oil", "Triphala"], "rec": "Apply Aloe Vera gel and take Triphala"},
    "fistula": {"plants": ["Triphala Guggul", "Turmeric", "Neem"], "rec": "Take Triphala Guggul under guidance"},
    "flat feet": {"plants": ["Ashwagandha", "Shallaki", "Exercises"], "rec": "Use Ashwagandha to support muscle strength"},
    "flatulence": {"plants": ["Hing (Asafoetida)", "Ajwain", "Ginger"], "rec": "Take Ajwain with warm water and Hing"},
    "flu": {"plants": ["Giloy", "Tulsi", "Ginger"], "rec": "Drink Giloy and Tulsi decoction"},
    "food poisoning": {"plants": ["Ginger", "Garlic", "Lemon"], "rec": "Drink Ginger tea or chew Garlic"},
    "fracture": {"plants": ["Hadijod", "Arjuna", "Turmeric"], "rec": "Seek medical help; Hadijod supports bone healing"},
    "frostbite": {"plants": ["Aloe Vera", "Ginger", "Warm compress"], "rec": "Apply Aloe Vera gel and keep area warm"},
    "fungal infection": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Apply Neem oil or Garlic paste to the affected area"},
    "gallbladder": {"plants": ["Turmeric", "Dandelion", "Artichoke"], "rec": "Include Turmeric in your diet"},
    "gallstones": {"plants": ["Turmeric", "Lemon", "Olive oil"], "rec": "Drink warm Lemon water with Ginger"},
    "gangrene": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Emergency! Seek medical help immediately"},
    "gastric": {"plants": ["Ajwain", "Hing (Asafoetida)", "Ginger"], "rec": "Take Ajwain with warm water and Hing"},
    "gastritis": {"plants": ["Aloe Vera", "Licorice", "Coconut water"], "rec": "Drink Aloe Vera juice or Coconut water"},
    "gigantism": {"plants": ["Ashwagandha", "Brahmi", "Shankhpushpi"], "rec": "Consult an endocrinologist; Ashwagandha supports balance"},
    "glaucoma": {"plants": ["Triphala", "Bilberry", "Amla"], "rec": "Wash eyes with Triphala water and consume Amla"},
    "goiter": {"plants": ["Kanchanar Guggul", "Iodized salt", "Kelp"], "rec": "Take Kanchanar Guggul under guidance"},
    "gonorrhea": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Seek medical treatment; Neem and Turmeric support immunity"},
    "gout": {"plants": ["Guggul", "Ginger", "Turmeric"], "rec": "Take Guggul or drink Ginger tea"},
    "gray hair": {"plants": ["Bhringraj", "Amla", "Curry leaves"], "rec": "Apply Bhringraj oil or consume Amla"},
    "gum disease": {"plants": ["Neem", "Clove", "Babool"], "rec": "Massage gums with Clove oil or use Neem water"},
    "gum problems": {"plants": ["Clove oil", "Babool", "Neem"], "rec": "Massage gums with Clove oil or use Babool"},
    "hair fall": {"plants": ["Bhringraj", "Amla", "Neem"], "rec": "Apply oil or paste of Bhringraj, Amla or Neem"},
    "hangnail": {"plants": ["Coconut oil", "Aloe Vera", "Vitamin E"], "rec": "Apply Coconut oil or Aloe Vera gel"},
    "headache": {"plants": ["Peppermint", "Ginger", "Lavender"], "rec": "Apply oil of Peppermint or drink Ginger tea"},
    "hearing loss": {"plants": ["Ginkgo Biloba", "Brahmi", "Sesame oil"], "rec": "Use Ginkgo Biloba to support ear health"},
    "heart": {"plants": ["Garlic", "Arjuna"], "rec": "Drink decoction of Garlic or Arjuna"},
    "heart attack": {"plants": ["Arjuna", "Garlic", "Ginger"], "rec": "Emergency! Seek medical help immediately"},
    "heart failure": {"plants": ["Arjuna", "Ashwagandha", "Punarnava"], "rec": "Consult a doctor; drink Arjuna bark decoction"},
    "heartburn": {"plants": ["Aloe Vera", "Fennel", "Cold milk"], "rec": "Drink Aloe Vera juice or chew Fennel"},
    "heat rash": {"plants": ["Aloe Vera", "Sandalwood", "Cucumber"], "rec": "Apply Aloe Vera gel or Sandalwood paste"},
    "heavy periods": {"plants": ["Ashoka", "Lodhra", "Hibiscus"], "rec": "Take Ashoka bark decoction"},
    "heel pain": {"plants": ["Ginger", "Turmeric", "Sesame oil"], "rec": "Apply warm Ginger paste to the heel"},
    "hemophilia": {"plants": ["Amla", "Turmeric", "Green Tea"], "rec": "Seek medical help; Amla helps support blood health"},
    "hepatitis": {"plants": ["Bhumi Amla", "Turmeric", "Giloy"], "rec": "Take Bhumi Amla decoction under guidance"},
    "hernia": {"plants": ["Aloe Vera juice", "Ginger", "Licorice"], "rec": "Drink Aloe Vera juice to reduce inflammation"},
    "herpes": {"plants": ["Neem", "Aloe Vera", "Licorice"], "rec": "Apply Neem oil or Aloe Vera gel to sores"},
    "hiccups": {"plants": ["Ginger", "Honey", "Sugar"], "rec": "Take a teaspoon of Sugar or Ginger with Honey"},
    "high blood pressure": {"plants": ["Garlic", "Hibiscus", "Arjuna"], "rec": "Drink Arjuna tea or chew raw Garlic"},
    "high uric acid": {"plants": ["Guggul", "Ginger", "Coriander seeds"], "rec": "Drink Coriander seed water"},
    "hiv": {"plants": ["Ashwagandha", "Amla", "Giloy"], "rec": "Consult a doctor; use Ashwagandha and Giloy for immunity"},
    "hives": {"plants": ["Aloe Vera", "Turmeric", "Mint"], "rec": "Apply Aloe Vera gel or Mint paste"},
    "hpv": {"plants": ["Tea Tree oil", "Neem", "Turmeric"], "rec": "Apply Tea Tree oil or Neem oil to warts"},
    "hyperopia": {"plants": ["Amla", "Triphala", "Carrot juice"], "rec": "Consume Amla and Carrot juice regularly"},
    "hypoglycemia": {"plants": ["Licorice", "Dates", "Raisins"], "rec": "Consume Dates or Raisins for a quick sugar boost"},
    "hypothermia": {"plants": ["Ginger tea", "Cinnamon", "Warm fluids"], "rec": "Drink warm Ginger or Cinnamon tea; seek medical help"},
    "immunity": {"plants": ["Amla", "Turmeric", "Giloy"], "rec": "Drink or chew Amla, Turmeric or Giloy"},
    "indigestion": {"plants": ["Peppermint", "Ginger", "Fennel"], "rec": "Drink Fennel tea or chew Ginger"},
    "infertility": {"plants": ["Ashwagandha", "Shatavari", "Gokshura"], "rec": "Take Ashwagandha or Shatavari with milk"},
    "inflammation": {"plants": ["Turmeric", "Ginger", "Shallaki"], "rec": "Apply Turmeric paste or drink Ginger tea"},
    "ingrown nail": {"plants": ["Tea Tree oil", "Epsom Salt", "Neem"], "rec": "Soak in Epsom Salt water and apply Tea Tree oil"},
    "injury": {"plants": ["Turmeric", "Arnica", "Ginger"], "rec": "Apply Turmeric paste or Arnica gel"},
    "insect sting": {"plants": ["Baking Soda", "Basil", "Honey"], "rec": "Apply Honey or crushed Basil leaves"},
    "insomnia": {"plants": ["Ashwagandha", "Chamomile"], "rec": "Drink with milk Ashwagandha or Chamomile tea"},
    "irregular periods": {"plants": ["Aloe Vera", "Papaya", "Ginger"], "rec": "Consume raw Papaya or Aloe Vera gel"},
    "itching": {"plants": ["Neem", "Aloe Vera", "Turmeric"], "rec": "Apply Aloe Vera gel or Neem oil"},
    "jaundice": {"plants": ["Bhumi Amla", "Papaya leaves", "Sugarcane"], "rec": "Drink Bhumi Amla juice or Sugarcane juice"},
    "jock itch": {"plants": ["Neem", "Turmeric", "Aloe Vera"], "rec": "Apply Neem oil or Aloe Vera gel"},
    "joint pain": {"plants": ["Nirgundi", "Shallaki", "Sesame"], "rec": "Apply oil of Nirgundi or Sesame"},
    "joint stiffness": {"plants": ["Castor oil", "Nirgundi", "Ginger"], "rec": "Massage with warm Castor oil or Nirgundi"},
    "kidney": {"plants": ["Punarnava", "Gokshura"], "rec": "Drink decoction of Punarnava or Gokshura"},
    "kidney health": {"plants": ["Punarnava", "Gokshura", "Coriander"], "rec": "Drink Punarnava decoction or Coriander water"},
    "kidney stones": {"plants": ["Punarnava", "Gokshura", "Kulthi"], "rec": "Drink Kulthi (Horse Gram) water daily"},
    "knee pain": {"plants": ["Nirgundi", "Sesame oil", "Turmeric"], "rec": "Massage with Nirgundi oil and take Turmeric"},
    "kyphosis": {"plants": ["Ashwagandha", "Shallaki", "Yoga"], "rec": "Take Ashwagandha to support muscle health"},
    "labyrinthitis": {"plants": ["Ginger", "Ginkgo Biloba", "Amla"], "rec": "Chew Ginger to reduce dizziness"},
    "laryngitis": {"plants": ["Licorice", "Ginger", "Honey"], "rec": "Chew Licorice (Mulethi) or drink Ginger-Honey tea"},
    "leg swelling": {"plants": ["Coriander seeds", "Punarnava", "Ginger"], "rec": "Drink Coriander seed water or Punarnava decoction"},
    "leprosy": {"plants": ["Neem", "Turmeric", "Bakuchi"], "rec": "Consult a doctor; Neem and Bakuchi help skin health"},
    "leucorrhea": {"plants": ["Lodhra", "Ashoka", "Fenugreek"], "rec": "Drink Fenugreek water or take Lodhra decoction"},
    "leukemia": {"plants": ["Ashwagandha", "Turmeric", "Wheatgrass"], "rec": "Seek medical treatment; Ashwagandha supports immunity"},
    "lice": {"plants": ["Neem oil", "Camphor", "Custard apple seeds"], "rec": "Apply Neem oil with Camphor to the scalp"},
    "liver": {"plants": ["Bhumi Amla", "Turmeric"], "rec": "Drink juice of Bhumi Amla or Turmeric"},
    "liver cirrhosis": {"plants": ["Bhumi Amla", "Punarnava", "Milk Thistle"], "rec": "Take Bhumi Amla or Milk Thistle under guidance"},
    "low blood pressure": {"plants": ["Saffron", "Raisins", "Licorice"], "rec": "Soak Raisins overnight and consume in morning"},
    "low libido": {"plants": ["Ashwagandha", "Safed Musli", "Gokshura"], "rec": "Take Ashwagandha or Safed Musli with milk"},
    "low platelet": {"plants": ["Papaya leaves", "Giloy", "Amla"], "rec": "Drink Papaya leaf juice or Giloy decoction"},
    "low sperm count": {"plants": ["Ashwagandha", "Shatavari", "Gokshura"], "rec": "Take Ashwagandha or Shatavari with milk"},
    "lumps": {"plants": ["Kanchanar Guggul", "Turmeric", "Garlic"], "rec": "Seek medical diagnosis; Kanchanar Guggul may help"},
    "lupus": {"plants": ["Turmeric", "Ginger", "Green Tea"], "rec": "Include Turmeric and Green Tea in your diet"},
    "lyme disease": {"plants": ["Turmeric", "Garlic", "Giloy"], "rec": "Consult a doctor; include Turmeric and Garlic in diet"},
    "macular degeneration": {"plants": ["Amla", "Saffron", "Bilberry"], "rec": "Include Amla and Saffron in your diet"},
    "malaria": {"plants": ["Giloy", "Neem", "Papaya leaves"], "rec": "Drink Giloy decoction or Papaya leaf juice"},
    "malnutrition": {"plants": ["Amla", "Shatavari", "Ashwagandha"], "rec": "Take Ashwagandha and Amla to support nutrition"},
    "mastitis": {"plants": ["Turmeric", "Garlic", "Warm compress"], "rec": "Apply warm compress and include Turmeric in diet"},
    "measles": {"plants": ["Neem", "Turmeric", "Licorice"], "rec": "Use Neem water for bathing and drink Licorice tea"},
    "melasma": {"plants": ["Aloe Vera", "Lemon", "Turmeric"], "rec": "Apply Aloe Vera gel with a drop of Lemon juice"},
    "memory": {"plants": ["Brahmi", "Shankhpushpi"], "rec": "Drink with milk Brahmi or Shankhpushpi"},
    "meningitis": {"plants": ["Turmeric", "Garlic", "Neem"], "rec": "Emergency! Seek medical help immediately"},
    "menopause": {"plants": ["Shatavari", "Ashoka", "Black Cohosh"], "rec": "Take Shatavari or Ashoka decoction"},
    "menstrual cramps": {"plants": ["Ginger", "Fenugreek", "Aloe Vera"], "rec": "Drink Ginger tea or Fenugreek water"},
    "menstrual pain": {"plants": ["Ginger", "Fenugreek", "Aloe Vera"], "rec": "Drink Ginger tea or Fenugreek water"},
    "migraine": {"plants": ["Peppermint", "Ginger", "Lavender"], "rec": "Apply Peppermint oil or drink Ginger tea"},
    "moles": {"plants": ["Castor oil", "Garlic", "Honey"], "rec": "Apply Castor oil or Garlic paste gently"},
    "mononucleosis": {"plants": ["Ashwagandha", "Giloy", "Turmeric"], "rec": "Take Ashwagandha or Giloy for immunity"},
    "morning fatigue": {"plants": ["Ashwagandha", "Ginseng", "Tulsi"], "rec": "Drink Tulsi tea or take Ashwagandha"},
    "morning sickness": {"plants": ["Ginger", "Lemon", "Peppermint"], "rec": "Sip Ginger tea or smell fresh Lemon"},
    "mosquito bites": {"plants": ["Neem", "Aloe Vera", "Basil"], "rec": "Apply Neem oil or Aloe Vera gel on the bite"},
    "motion sickness": {"plants": ["Ginger", "Peppermint", "Cardamom"], "rec": "Chew Ginger or Cardamom while traveling"},
    "mouth ulcers": {"plants": ["Honey", "Coconut oil", "Licorice"], "rec": "Apply Honey or chew Licorice (Mulethi)"},
    "multiple sclerosis": {"plants": ["Ashwagandha", "Turmeric", "Ginger"], "rec": "Consult a doctor; Ashwagandha helps nerve health"},
    "mumps": {"plants": ["Ginger", "Aloe Vera", "Peepal leaves"], "rec": "Apply Ginger paste to the swelling"},
    "murmur": {"plants": ["Arjuna", "Garlic", "Hawthorn"], "rec": "Consult a cardiologist; Arjuna supports heart health"},
    "muscle cramps": {"plants": ["Epsom Salt", "Ginger", "Banana"], "rec": "Soak in Epsom Salt bath or drink Ginger tea"},
    "muscle pain": {"plants": ["Arnica", "Epsom Salt"], "rec": "Apply gel of Arnica or Epsom Salt bath"},
    "muscular dystrophy": {"plants": ["Ashwagandha", "Shatavari", "Bala"], "rec": "Take Ashwagandha or Bala to support muscle strength"},
    "myasthenia gravis": {"plants": ["Ashwagandha", "Brahmi", "Shatavari"], "rec": "Take Ashwagandha to support nerve-muscle health"},
    "myopia": {"plants": ["Amla", "Triphala", "Carrot juice"], "rec": "Consume Amla and Carrot juice regularly"},
    "nail biting": {"plants": ["Neem oil", "Bitter Gourd juice"], "rec": "Apply bitter Neem oil or Bitter Gourd juice to nails"},
    "nail fungus": {"plants": ["Neem oil", "Tea Tree oil", "Garlic"], "rec": "Apply Tea Tree oil or Neem oil to the nail"},
    "narcolepsy": {"plants": ["Brahmi", "Ashwagandha", "Ginseng"], "rec": "Take Brahmi to support alertness"},
    "nausea": {"plants": ["Ginger", "Peppermint", "Lemon"], "rec": "Chew Ginger or drink Peppermint tea"},
    "neck pain": {"plants": ["Sesame oil", "Ginger", "Turmeric"], "rec": "Massage with warm Sesame oil"},
    "neuralgia": {"plants": ["Ashwagandha", "Ginger", "Turmeric"], "rec": "Take Ashwagandha to support nerve health"},
    "neuropathy": {"plants": ["Ashwagandha", "Turmeric", "Castor oil"], "rec": "Take Ashwagandha or massage with Castor oil"},
    "night blindness": {"plants": ["Amla", "Carrot", "Spinach"], "rec": "Consume Carrot juice and Amla regularly"},
    "nightmares": {"plants": ["Ashwagandha", "Brahmi", "Chamomile"], "rec": "Drink Ashwagandha with milk or Chamomile tea before bed"},
    "nosebleed": {"plants": ["Pomegranate juice", "Coriander", "Durva grass"], "rec": "Inhale scent of fresh Coriander"},
    "numbness": {"plants": ["Ashwagandha", "Castor oil", "Ginger"], "rec": "Massage with warm Castor oil and take Ashwagandha"},
    "obesity": {"plants": ["Guggul", "Garlic", "Lemon"], "rec": "Drink warm water with Lemon and Honey in the morning"},
    "ocd": {"plants": ["Ashwagandha", "Brahmi", "Valerian"], "rec": "Take Ashwagandha or Brahmi to reduce stress"},
    "oral health": {"plants": ["Clove", "Neem"], "rec": "Apply oil of Clove or paste of Neem"},
    "osteoarthritis": {"plants": ["Shallaki", "Guggul", "Sesame oil"], "rec": "Take Shallaki or Guggul capsules"},
    "osteoporosis": {"plants": ["Arjuna", "Ashwagandha", "Sesame seeds"], "rec": "Consume Sesame seeds or Arjuna bark decoction"},
    "otitis media": {"plants": ["Garlic oil", "Neem oil", "Mullein"], "rec": "Warm Garlic oil and use as ear drops"},
    "ovarian cysts": {"plants": ["Kanchanar Guggul", "Shatavari", "Aloe Vera"], "rec": "Take Kanchanar Guggul under guidance"},
    "overdose": {"plants": ["Activated Charcoal", "Ginger", "Lemon"], "rec": "Emergency! Seek medical help immediately"},
    "pain": {"plants": ["Ginger", "Turmeric", "Shallaki"], "rec": "Drink Ginger tea or take Turmeric"},
    "painful urination": {"plants": ["Coriander seeds", "Gokshura", "Coconut water"], "rec": "Drink Coriander seed water"},
    "palpitations": {"plants": ["Arjuna", "Ashwagandha", "Brahmi"], "rec": "Drink Arjuna bark decoction"},
    "pancreas": {"plants": ["Turmeric", "Ginger", "Amla"], "rec": "Include Turmeric and Amla in diet"},
    "paralysis": {"plants": ["Brahmi", "Ashwagandha", "Vacha"], "rec": "Consult a neurologist; Ashwagandha supports nerve health"},
    "parkinson": {"plants": ["Mucuna Pruriens (Kapikacchu)", "Ashwagandha"], "rec": "Take Kapikacchu powder under expert guidance"},
    "parkinson's": {"plants": ["Kapikacchu", "Ashwagandha", "Brahmi"], "rec": "Take Kapikacchu under expert guidance"},
    "pcos": {"plants": ["Shatavari", "Cinnamon", "Spearmint"], "rec": "Drink Spearmint tea or take Shatavari"},
    "pellagra": {"plants": ["Peanuts", "Mushrooms", "Sunflower seeds"], "rec": "Include Peanuts and Mushrooms in your diet"},
    "pelvic inflammatory disease": {"plants": ["Turmeric", "Garlic", "Neem"], "rec": "Seek medical help; include Turmeric and Garlic"},
    "peritonitis": {"plants": ["Turmeric", "Garlic", "Echinacea"], "rec": "Emergency condition; seek medical help immediately"},
    "pertussis": {"plants": ["Ginger", "Tulsi", "Honey"], "rec": "Drink Ginger-Tulsi tea with Honey"},
    "pharyngitis": {"plants": ["Turmeric", "Salt", "Licorice"], "rec": "Gargle with warm Salt and Turmeric water"},
    "phobias": {"plants": ["Ashwagandha", "Brahmi", "Lavender"], "rec": "Take Ashwagandha or use Lavender oil for relaxation"},
    "piles": {"plants": ["Buttermilk", "Triphala", "Aloe Vera"], "rec": "Drink Buttermilk and apply Aloe Vera gel"},
    "plantar fasciitis": {"plants": ["Ginger", "Turmeric", "Sesame oil"], "rec": "Apply warm Ginger paste to the heel"},
    "pleurisy": {"plants": ["Ginger", "Turmeric", "Garlic"], "rec": "Seek medical help; use Ginger to reduce pain"},
    "pneumonia": {"plants": ["Tulsi", "Ginger", "Garlic"], "rec": "Seek immediate medical help; Tulsi and Ginger support lungs"},
    "poison ivy": {"plants": ["Jewelweed", "Aloe Vera", "Oatmeal"], "rec": "Apply Aloe Vera gel or Oatmeal paste"},
    "poisoning": {"plants": ["Activated Charcoal", "Ginger", "Lemon"], "rec": "Emergency! Seek medical help immediately"},
    "polio": {"plants": ["Ashwagandha", "Bala", "Brahmi"], "rec": "Consult a doctor; use Ashwagandha for muscle health"},
    "postpartum depression": {"plants": ["Ashwagandha", "Brahmi", "Saffron"], "rec": "Take Ashwagandha or Brahmi with milk"},
    "premature ejaculation": {"plants": ["Ashwagandha", "Shatavari", "Safed Musli"], "rec": "Take Ashwagandha or Shatavari with milk"},
    "prickly heat": {"plants": ["Sandalwood", "Multani Mitti", "Aloe Vera"], "rec": "Apply Sandalwood paste or Aloe Vera gel"},
    "prostate": {"plants": ["Gokshura", "Varuna", "Pumpkin seeds"], "rec": "Consume Pumpkin seeds or Gokshura decoction"},
    "prostatitis": {"plants": ["Gokshura", "Turmeric", "Saw Palmetto"], "rec": "Take Gokshura decoction or Turmeric"},
    "psoriasis": {"plants": ["Neem", "Aloe Vera", "Turmeric"], "rec": "Apply Neem oil or Aloe Vera gel"},
    "ptsd": {"plants": ["Ashwagandha", "Brahmi", "Chamomile"], "rec": "Take Ashwagandha or drink Chamomile tea"},
    "rabies": {"plants": ["Turmeric", "Garlic", "Neem"], "rec": "Emergency! Seek medical help immediately"},
    "rash": {"plants": ["Aloe Vera", "Neem", "Sandalwood"], "rec": "Apply Aloe Vera gel or Sandalwood paste"},
    "restless leg syndrome": {"plants": ["Ashwagandha", "Magnesium rich herbs", "Valerian"], "rec": "Take Ashwagandha or drink Valerian tea"},
    "rheumatoid arthritis": {"plants": ["Shallaki", "Guggul", "Ginger"], "rec": "Take Shallaki or Guggul for joint health"},
    "rhinitis": {"plants": ["Tulsi", "Ginger", "Turmeric"], "rec": "Drink Tulsi-Ginger tea"},
    "rickets": {"plants": ["Sunlight", "Cod Liver Oil", "Mushroom"], "rec": "Get morning sunlight and consume Vitamin D rich foods"},
    "ringworm": {"plants": ["Neem", "Garlic", "Turmeric"], "rec": "Apply Garlic paste or Neem oil"},
    "rocky mountain spotted fever": {"plants": ["Turmeric", "Garlic", "Giloy"], "rec": "Consult a doctor; include Turmeric and Garlic in diet"},
    "rosacea": {"plants": ["Aloe Vera", "Green Tea", "Cucumber"], "rec": "Apply cold Green Tea compress or Aloe Vera"},
    "rubella": {"plants": ["Neem", "Turmeric", "Tulsi"], "rec": "Use Neem water for bathing and drink Tulsi tea"},
    "scabies": {"plants": ["Neem", "Turmeric", "Tea Tree oil"], "rec": "Apply Neem oil or Turmeric paste"},
    "scars": {"plants": ["Aloe Vera", "Vitamin E oil", "Honey"], "rec": "Apply Aloe Vera gel or Honey to the scar"},
    "schizophrenia": {"plants": ["Brahmi", "Ashwagandha", "Jatamansi"], "rec": "Consult a psychiatrist; Brahmi supports brain health"},
    "sciatica": {"plants": ["Nirgundi", "Garlic", "Shallaki"], "rec": "Consume Garlic milk or apply Nirgundi oil"},
    "scleroderma": {"plants": ["Aloe Vera", "Turmeric", "Ginger"], "rec": "Apply Aloe Vera gel to hardened skin"},
    "scoliosis": {"plants": ["Ashwagandha", "Shallaki", "Yoga"], "rec": "Take Ashwagandha to support muscle health"},
    "scurvy": {"plants": ["Amla", "Lemon", "Orange"], "rec": "Consume Amla juice or Lemon water daily"},
    "seizures": {"plants": ["Brahmi", "Shankhpushpi", "Vacha"], "rec": "Emergency! Seek medical help immediately"},
    "sepsis": {"plants": ["Turmeric", "Garlic", "Echinacea"], "rec": "Emergency! Seek medical help immediately"},
    "shock": {"plants": ["Ashwagandha", "Brahmi", "Tulsi"], "rec": "Emergency! Seek medical help immediately"},
    "shoulder pain": {"plants": ["Shallaki", "Ginger", "Turmeric"], "rec": "Apply Ginger paste or take Shallaki"},
    "sinus": {"plants": ["Eucalyptus oil", "Ginger", "Tulsi"], "rec": "Inhale Eucalyptus steam or drink Ginger-Tulsi tea"},
    "sinusitis": {"plants": ["Eucalyptus oil", "Ginger", "Tulsi"], "rec": "Inhale Eucalyptus steam or drink Ginger-Tulsi tea"},
    "skin": {"plants": ["Neem", "Turmeric", "Aloe Vera"], "rec": "Apply paste of Neem, Turmeric or Aloe Vera"},
    "skin cancer": {"plants": ["Turmeric", "Green Tea", "Aloe Vera"], "rec": "Consult an oncologist; Turmeric supports skin health"},
    "sleep apnea": {"plants": ["Turmeric", "Ginger", "Peppermint"], "rec": "Drink Turmeric milk or use Peppermint oil steam"},
    "smallpox": {"plants": ["Neem", "Turmeric", "Tulsi"], "rec": "Emergency! Seek medical help; Neem supports skin health"},
    "snoring": {"plants": ["Turmeric", "Ginger", "Peppermint"], "rec": "Drink Turmeric milk or use Peppermint oil steam"},
    "sores": {"plants": ["Neem", "Turmeric", "Honey"], "rec": "Apply Neem paste or Honey to the sore"},
    "sprain": {"plants": ["Turmeric", "Salt", "Eucalyptus oil"], "rec": "Apply warm Turmeric and Salt paste"},
    "stds": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Seek medical treatment; Neem and Turmeric support immunity"},
    "stiff neck": {"plants": ["Sesame oil", "Ginger", "Eucalyptus"], "rec": "Massage with warm Sesame oil"},
    "stomach ulcer": {"plants": ["Aloe Vera", "Licorice", "Cabbage juice"], "rec": "Drink Aloe Vera juice or Cabbage juice"},
    "strabismus": {"plants": ["Amla", "Brahmi", "Triphala"], "rec": "Use Brahmi to support eye nerve health"},
    "strain": {"plants": ["Ginger", "Turmeric", "Arnica"], "rec": "Apply Arnica gel or Ginger paste"},
    "stress": {"plants": ["Ashwagandha", "Brahmi", "Jatamansi"], "rec": "Drink or apply oil of Ashwagandha or Jatamansi"},
    "stretch marks": {"plants": ["Aloe Vera", "Coconut oil", "Castor oil"], "rec": "Massage with Coconut oil or Aloe Vera"},
    "stroke": {"plants": ["Brahmi", "Ashwagandha", "Ginkgo Biloba"], "rec": "Emergency! Seek medical help immediately"},
    "stye": {"plants": ["Triphala", "Guava leaves", "Turmeric"], "rec": "Warm compress with Guava leaf decoction"},
    "sun tanning": {"plants": ["Aloe Vera", "Cucumber", "Curd"], "rec": "Apply a mix of Curd and Cucumber juice"},
    "sunburn": {"plants": ["Aloe Vera", "Cucumber", "Coconut water"], "rec": "Apply Aloe Vera gel or Cucumber juice"},
    "sunstroke": {"plants": ["Onion juice", "Amla", "Coconut water"], "rec": "Apply Onion juice behind ears or drink Coconut water"},
    "sweating": {"plants": ["Sandalwood", "Sage", "Witch Hazel"], "rec": "Apply Sandalwood paste or drink Sage tea"},
    "syphilis": {"plants": ["Neem", "Turmeric", "Garlic"], "rec": "Seek medical treatment; Neem and Turmeric support immunity"},
    "tennis elbow": {"plants": ["Ginger", "Turmeric", "Epsom Salt"], "rec": "Apply Ginger paste and use Epsom Salt soak"},
    "tension headache": {"plants": ["Peppermint", "Lavender", "Chamomile"], "rec": "Apply Lavender oil or drink Chamomile tea"},
    "tetanus": {"plants": ["Turmeric", "Garlic", "Neem"], "rec": "Emergency! Seek medical help immediately"},
    "throat": {"plants": ["Turmeric", "Salt", "Licorice (Mulethi)"], "rec": "Gargle or drink Turmeric, Salt or Licorice"},
    "thrombosis": {"plants": ["Garlic", "Ginger", "Turmeric"], "rec": "Consult a doctor; include Garlic and Turmeric in diet"},
    "thrush": {"plants": ["Neem", "Curd", "Turmeric"], "rec": "Gargle with Neem water and include Curd in diet"},
    "thyroid": {"plants": ["Kanchanar Guggul", "Ashwagandha", "Coriander"], "rec": "Drink Coriander water or take Ashwagandha"},
    "tingling": {"plants": ["Ashwagandha", "Turmeric", "Castor oil"], "rec": "Take Ashwagandha to support nerve health"},
    "tinnitus": {"plants": ["Garlic oil", "Ginkgo Biloba", "Sesame oil"], "rec": "Warm Sesame oil and use as ear drops"},
    "tmj": {"plants": ["Ginger", "Turmeric", "Warm compress"], "rec": "Apply warm Ginger paste to the jaw"},
    "tongue coating": {"plants": ["Neem", "Turmeric", "Salt"], "rec": "Scrape tongue and gargle with Salt water"},
    "tonsillitis": {"plants": ["Turmeric", "Salt", "Licorice"], "rec": "Gargle with warm Salt and Turmeric water"},
    "toothache": {"plants": ["Clove", "Neem", "Guava leaves"], "rec": "Apply Clove oil or chew Guava leaves"},
    "tremors": {"plants": ["Ashwagandha", "Kapikacchu", "Brahmi"], "rec": "Take Ashwagandha or Kapikacchu under guidance"},
    "trichomoniasis": {"plants": ["Neem", "Garlic", "Curd"], "rec": "Use Neem water for washing and include Garlic in diet"},
    "tuberculosis": {"plants": ["Ashwagandha", "Amla", "Garlic"], "rec": "Consult a doctor; use Ashwagandha for immunity"},
    "typhoid": {"plants": ["Tulsi", "Ginger", "Garlic"], "rec": "Drink Tulsi-Ginger tea"},
    "underweight": {"plants": ["Ashwagandha", "Shatavari", "Banana"], "rec": "Take Ashwagandha or Shatavari with milk"},
    "urethritis": {"plants": ["Punarnava", "Gokshura", "Turmeric"], "rec": "Take Punarnava or Gokshura decoction"},
    "uti": {"plants": ["Cranberry", "Coriander", "Gokshura"], "rec": "Drink Coriander water or Cranberry juice"},
    "vaginal discharge": {"plants": ["Lodhra", "Ashoka", "Fenugreek"], "rec": "Drink Fenugreek water or Lodhra decoction"},
    "vaginal infection": {"plants": ["Neem", "Tea Tree oil", "Curd"], "rec": "Use Neem water for washing and include Curd in diet"},
    "varicose veins": {"plants": ["Gotu Kola", "Horse Chestnut", "Witch Hazel"], "rec": "Apply Witch Hazel or consume Gotu Kola"},
    "vertigo": {"plants": ["Ginger", "Amla", "Ginkgo Biloba"], "rec": "Chew Ginger or drink Amla juice"},
    "vitiligo": {"plants": ["Bakuchi", "Turmeric", "Ginger"], "rec": "Apply Bakuchi oil under expert guidance"},
    "vomiting": {"plants": ["Ginger", "Lemon", "Mint"], "rec": "Sip Ginger tea or Lemon water"},
    "warts": {"plants": ["Garlic", "Tea Tree oil", "Aloe Vera"], "rec": "Apply crushed Garlic or Tea Tree oil to the wart"},
    "weakness": {"plants": ["Ashwagandha", "Shatavari", "Amla"], "rec": "Take Ashwagandha or Shatavari with milk"},
    "weight gain": {"plants": ["Ashwagandha", "Shatavari", "Dates"], "rec": "Consume Ashwagandha or Shatavari with milk"},
    "weight loss": {"plants": ["Green Tea", "Guggul", "Triphala"], "rec": "Drink Green Tea or Triphala"},
    "worms": {"plants": ["Vidanga", "Neem", "Pumpkin seeds"], "rec": "Consume Vidanga powder or Neem leaves"},
    "wound": {"plants": ["Turmeric", "Honey", "Neem"], "rec": "Apply paste of Turmeric, Honey or Neem"},
    "wounds": {"plants": ["Turmeric", "Honey", "Neem"], "rec": "Apply Turmeric and Honey paste to the wound"},
    "wrinkles": {"plants": ["Aloe Vera", "Coconut oil", "Rosehip oil"], "rec": "Massage with Coconut oil or apply Aloe Vera"},
    "yeast infection": {"plants": ["Neem", "Garlic", "Curd"], "rec": "Use Neem water for washing and include Curd in diet"},
    "zika": {"plants": ["Giloy", "Tulsi", "Ginger"], "rec": "Drink Giloy and Tulsi decoction"},
}

# Serious conditions that require immediate medical attention
# --- UTILITY FUNCTIONS ---
def normalize_text(text):
    """Removes all whitespace and converts to lowercase for robust matching."""
    if not text:
        return ""
    return "".join(text.lower().split())

SERIOUS_CONDITIONS = [
    "cancer", "heart attack", "stroke", "fracture", "broken bone", "bleeding", 
    "unconscious", "chest pain", "difficulty breathing", "seizure", "poisoning",
    "emergency", "surgery", "tumor", "hiv", "aids", "paralysis", "kidney failure",
    "pneumonia", "tuberculosis", "meningitis", "hepatitis", "appendicitis", 
    "pancreatitis", "aneurysm", "heart failure", "liver failure", 
    "respiratory failure", "organ failure", "internal bleeding", "severe trauma",
    "coma", "overdose", "ebola", "cholera", "brain injury", "sepsis", 
    "rabies", "tetanus", "leukemia", "lymphoma", "melanoma", "anaphylaxis",
    "shock", "hypothermia", "gangrene", "encephalitis", "peritonitis",
    "hemophilia", "thrombosis", "atherosclerosis", "angina", "epilepsy",
    "multiple sclerosis", "cerebral palsy", "schizophrenia", "bipolar disorder",
    "suicidal thoughts", "severe bleeding", "venomous bite", "snake bite",
    "respiratory arrest", "cardiac arrest", "severe burn", "deep wound",
    "anthrax", "smallpox", "polio", "diphtheria", "zika"
]

# --- MISSING COMPONENTS START ---
# Load class names and plant info
class_names = {}
STATIC_PLANT_INFO = {}

def load_data():
    global class_names, STATIC_PLANT_INFO
    try:
        base_path = os.path.dirname(__file__)
        
        # Load class indices and invert to get class names
        class_indices_path = os.path.join(base_path, 'class_indices.json')
        if os.path.exists(class_indices_path):
            with open(class_indices_path, 'r') as f:
                indices = json.load(f)
                # indices is {"Name": index}, we want {index: "Name"}
                class_names = {int(v): k for k, v in indices.items()}
            print(f"DEBUG: Loaded {len(class_names)} class names.")
        else:
            print(f"DEBUG: class_indices.json not found at {class_indices_path}")
        
        # Load static plant info
        plant_info_path = os.path.join(base_path, 'plant_info.json')
        if os.path.exists(plant_info_path):
            with open(plant_info_path, 'r', encoding='utf-8') as f:
                STATIC_PLANT_INFO = json.load(f)
            print(f"DEBUG: Loaded info for {len(STATIC_PLANT_INFO)} plants.")
        else:
            print(f"DEBUG: plant_info.json not found at {plant_info_path}")

        # Check for model file
        model_path = os.path.join(base_path, 'herbal_model.keras')
        if os.path.exists(model_path):
            print(f"DEBUG: Confirmed herbal_model.keras exists at {model_path}")
        else:
            print(f"!!! CRITICAL ERROR: herbal_model.keras NOT FOUND at {model_path} !!!")
    except Exception as e:
        print(f"DEBUG: Error loading data files: {e}")

load_data()

_model = None
def get_model():
    global _model
    if _model is None:
        init_heavy_libs()
        base_path = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(base_path, 'herbal_model.keras')
        if os.path.exists(model_path):
            print(f"DEBUG: Loading model from {model_path}...", flush=True)
            try:
                _model = keras.models.load_model(model_path, compile=False)
                print("DEBUG: Model loaded successfully.", flush=True)
            except Exception as e:
                import traceback
                error_msg = traceback.format_exc()
                print(f"DEBUG: Error loading model:\n{error_msg}", flush=True)
        else:
            print(f"DEBUG: Model file not found at {model_path}", flush=True)
    return _model
# --- MISSING COMPONENTS END ---

def get_herbal_remedy_fallback(query):
    """Provides specific remedies for EACH problem detected in the user query."""
    query = query.lower().strip()
    normalized_query = normalize_text(query)
    print(f"DEBUG: get_herbal_remedy_fallback query: '{query}', normalized: '{normalized_query}'")
    
    # Check for serious conditions first
    if any(normalize_text(condition) in normalized_query for condition in SERIOUS_CONDITIONS):
        print("DEBUG: Serious condition detected")
        return (
            "⚠️ **Urgent Medical Notice**\n\n"
            "This condition requires immediate professional medical attention. "
            "Herbal remedies are not suitable for this problem. "
            "Please visit a doctor or emergency room immediately."
        )

    intro = "Here are the best herbal remedies for your query:\n\n"
    footer = "\n\n⚠️ *Note: If symptoms persist or are severe, please visit a doctor.*"
    
    results = []

    # Detect health problems
    detected_keys = []
    print(f"DEBUG: SYNONYMS has {len(SYNONYMS)} keys.")
    for key, syns in SYNONYMS.items():
        # Check both the main key and synonyms against normalized query
        norm_key = normalize_text(key)
        if norm_key in normalized_query or any(normalize_text(syn) in normalized_query for syn in syns):
            print(f"DEBUG: Detected key: {key}")
            if key not in detected_keys:
                detected_keys.append(key)
    
    # Generate remedy for EACH detected problem
    for key in detected_keys:
        remedy_data = FALLBACK_REMEDIES.get(key)
        if remedy_data:
            print(f"DEBUG: Found remedy data for {key}")
            plants_list = remedy_data.get("plants", [])
            rec = remedy_data.get("rec", "")
            
            problem_remedy = f"**For {key.capitalize()}:**\n"
            for i, plant in enumerate(plants_list, 1):
                problem_remedy += f"{i}. {plant.title()}\n"
            
            # Blank line and recommendation line
            problem_remedy += f"**Recommendation** :- {rec}"
            results.append(problem_remedy)

    # If no specific health problem detected, check for plant names
    if not results:
        for p_name, p_info in STATIC_PLANT_INFO.items():
            norm_p_name = normalize_text(p_name.replace("_", ""))
            if norm_p_name in normalized_query:
                clean_name = p_name.replace("_", " ")
                description = p_info.get('description', '').split('.')[0]
                if description:
                    description = description[0].upper() + description[1:] + "."
                results.append(f"**For {clean_name}:**\n1. {clean_name.title()}\n**Recommendation** :- {description}")
                break

    if results:
        return intro + "\n\n".join(results) + footer
    
    return "I'm sorry, I couldn't find a specific herbal remedy for that. Please consult a professional herbalist or a doctor for guidance."

def preprocess_image(image):
    init_heavy_libs()
    # 1. Handle EXIF orientation (important for mobile uploads)
    image = ImageOps.exif_transpose(image)
    
    # 2. Convert to RGB
    image = image.convert("RGB")
    
    # 3. Standard Preprocessing
    target_size = (224, 224)
    image = image.resize(target_size, Image.Resampling.LANCZOS)
    
    img_array = np.array(image).astype(np.float32)
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

@app.route("/predict", methods=["POST"])
def predict():
    print("\n--- NEW PREDICTION REQUEST ---")
    try:
        if "image" not in request.files:
            return jsonify({"error": "No image uploaded"}), 400
            
        file = request.files["image"]
        if file.filename == '':
            return jsonify({"error": "No selected file"}), 400

        print(f"1. Processing file: {file.filename}")
        image = Image.open(file).convert("RGB")
        
        # Default values
        plant_name_clean = "Unknown Plant"
        confidence = 0.0
        details = {
            "scientific_name": "Identifying...",
            "description": "Fetching botanical details from our local database...",
            "benefits": ["Medicinal properties loading..."]
        }
        # Use local model for prediction
        print("3. Using local model for prediction...")
        try:
            current_model = get_model()
            if current_model is None:
                print("   ERROR: Local model not loaded.")
                return jsonify({"error": "Model not available"}), 500
                
            processed_img = preprocess_image(image)
            
            # The model has an internal Rescaling(1/255) layer (Layer 1), 
            # so we should provide raw pixels in [0, 255] range.
            print(f"   Input shape: {processed_img.shape}, Range: [{np.min(processed_img)}, {np.max(processed_img)}]")
            
            try:
                preds = current_model(processed_img, training=False)
                pred_array = preds.numpy()
                
                # Get top 5 for better debugging
                top_indices = np.argsort(pred_array[0])[-5:][::-1]
                top_confs = [pred_array[0][i] * 100 for i in top_indices]
                
                print("   Top Predictions:")
                for i in range(5):
                    idx_i = int(top_indices[i])
                    name_i = class_names.get(idx_i, f"Unknown({idx_i})")
                    print(f"      #{i+1}: {name_i} ({top_confs[i]:.4f}%)")
                
                best_idx = int(top_indices[0])
                confidence = float(top_confs[0])
                
            except Exception as pred_err:
                print(f"   Prediction failed: {pred_err}")
                raise pred_err
            
            plant_name_raw = class_names.get(best_idx, "Unknown Plant")
            plant_name_clean = plant_name_raw.replace("_", " ")
            print(f"   RESULT: {plant_name_clean} ({confidence:.2f}%)")
            
            # Low confidence check removed as per user request
            
            # Get details for the prediction
            # We use plant_name_raw for local model matching
            print(f"   Fetching static info for: {plant_name_raw}")
            if plant_name_raw in STATIC_PLANT_INFO:
                details = STATIC_PLANT_INFO[plant_name_raw]
            else:
                details = {
                    "scientific_name": "Botanical name unknown",
                    "description": f"{plant_name_clean} is a plant identified by our model.",
                    "benefits": ["General herbal uses"]
                }

        except Exception as model_err:
            print(f"Local model prediction error: {model_err}")
            return jsonify({"error": "Failed to identify plant"}), 500

        # Translations
        plant_name_te = plant_name_clean
        plant_name_hi = plant_name_clean
        details_te = {"description": details["description"], "benefits": list(details["benefits"]), "scientific_name": details.get("scientific_name", "N/A")}
        details_hi = {"description": details["description"], "benefits": list(details["benefits"]), "scientific_name": details.get("scientific_name", "N/A")}
        
        try:
            te_translator = GoogleTranslator(source='en', target='te')
            hi_translator = GoogleTranslator(source='en', target='hi')
            
            plant_name_te = te_translator.translate(plant_name_clean) or plant_name_clean
            plant_name_hi = hi_translator.translate(plant_name_clean) or plant_name_clean
            
            details_te["description"] = te_translator.translate(details["description"]) or details["description"]
            details_te["benefits"] = [te_translator.translate(b) or b for b in details["benefits"]]
            details_te["scientific_name"] = te_translator.translate(details.get("scientific_name", "N/A")) or details.get("scientific_name", "N/A")
            
            details_hi["description"] = hi_translator.translate(details["description"]) or details["description"]
            details_hi["benefits"] = [hi_translator.translate(b) or b for b in details["benefits"]]
            details_hi["scientific_name"] = hi_translator.translate(details.get("scientific_name", "N/A")) or details.get("scientific_name", "N/A")
            print("Prediction translations complete.")
        except Exception as e:
            print(f"Translation error: {e}")

        return jsonify({
            "plant": plant_name_clean,
            "plant_te": plant_name_te,
            "plant_hi": plant_name_hi,
            "confidence": round(confidence, 2),
            "details": details,
            "details_te": details_te,
            "details_hi": details_hi
        })
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"!!! PREDICTION ERROR !!!:\n{error_details}")
        base_path = os.path.dirname(os.path.abspath(__file__))
        log_path = os.path.join(base_path, "request_log.txt")
        with open(log_path, "a") as log_file:
            log_file.write(f"\n--- Prediction Error at {datetime.now()} ---\n{error_details}\n")
        return jsonify({"error": str(e)}), 500

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json
        query = data.get("query", "").strip().lower()
        normalized_query = normalize_text(query)
        
        if not query:
            return jsonify({
                "response": "I'm here to help! What herbal remedy are you looking for?",
                "response_te": "నేను సహాయం చేయడానికి ఇక్కడ ఉన్నాను! మీరు ఏ మూలికా నివారణ కోసం వెతుకుతున్నారు?",
                "response_hi": "मैं आपकी मदद के लिए यहाँ हूँ! आप किस हर्बल उपचार की तलाश कर रहे हैं?"
            })

        # Check for serious conditions first (STRICT SAFETY)
        # We normalize both the query and the condition to ignore spaces
        if any(normalize_text(condition) in normalized_query for condition in SERIOUS_CONDITIONS):
            urgent_msg = (
                "⚠️ **Urgent Medical Notice**\n\n"
                "This condition requires immediate professional medical attention. "
                "Herbal remedies are not suitable for this problem. "
                "Please visit a doctor or emergency room immediately."
            )
            return jsonify({
                "response": urgent_msg,
                "response_te": "⚠️ **అత్యవసర వైద్య గమనిక**\n\nఈ పరిస్థితికి తక్షణ వృత్తిపరమైన వైద్య సహాయం అవసరం. ఈ సమస్యకు మూలికా నివారణలు తగినవి కావు. దయచేసి వెంటనే డాక్టరును లేదా ఎమర్జెన్సీ రూమ్‌ను సందర్శించండి.",
                "response_hi": "⚠️ **तत्काल चिकित्सा सूचना**\n\nइस स्थिति के लिए तत्काल पेशेवर चिकित्सा ध्यान देने की आवश्यकता है। हर्बल उपचार इस समस्या के लिए उपयुक्त नहीं हैं। कृपया तुरंत डॉक्टर या आपातकालीन कक्ष में जाएँ।"
            })

        response_text_en = ""
        
        # 1. Try local fallback FIRST for known conditions
        print(f"DEBUG: Checking fallback for query: {query}")
        response_text_en = get_herbal_remedy_fallback(query)
        
        # If fallback returned the 'I'm sorry' message, it means it didn't find anything
        if "I'm sorry, I couldn't find a specific herbal remedy" in response_text_en:
            print("DEBUG: Fallback found nothing. Trying Gemini...")
            response_text_en = "" # Reset to allow Gemini to try
        else:
            print("DEBUG: Fallback found remedies.")

        # 2. If still nothing, return the final fallback
        if not response_text_en:
            response_text_en = "I'm sorry, I couldn't find a specific herbal remedy for that. Please consult a professional herbalist or a doctor for guidance."

        # Translations
        response_text_te = response_text_en
        response_text_hi = response_text_en

        try:
            # Clean text for better translation results (remove symbols that confuse translators)
            clean_text = response_text_en.replace("🌿", "").replace("📍", "").replace("💡", "").replace("⚠️", "").replace("**", "").replace("*", "").strip()
            
            # Translate if query is long enough to be a sentence
            if len(clean_text) > 2:
                te_translator = GoogleTranslator(source='auto', target='te')
                hi_translator = GoogleTranslator(source='auto', target='hi')
                
                translated_te = te_translator.translate(clean_text)
                translated_hi = hi_translator.translate(clean_text)
                
                if translated_te: response_text_te = translated_te
                if translated_hi: response_text_hi = translated_hi
                
            print("Chat translations complete.")
        except Exception as e:
            print(f"Chat translation error: {e}")

        return jsonify({
            "response": response_text_en,
            "response_te": response_text_te,
            "response_hi": response_text_hi
        })
    except Exception as e:
        print(f"Chat error: {str(e)}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    try:
        print("\n" + "="*50)
        print("  GREENMED AI SERVER IS STARTING")
        print("="*50)
        print(f"Local Access:   http://localhost:5000")
        
        # Try to get network IP
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            print(f"Network Access: http://{ip}:5000")
            print("\nNOTE: For camera access on network IP, you must enable")
            print("'Insecure origins treated as secure' in chrome://flags")
        except:
            pass
        print("="*50 + "\n")
        
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    except Exception as e:
        print(f"Flask server crashed with error: {e}", flush=True)
        import traceback
        traceback.print_exc()
    finally:
        print("Flask server has stopped.", flush=True)
