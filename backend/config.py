"""Configuration and verified wheat pest/disease baseline metadata."""
from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MODEL_PATH = BASE_DIR / "runs" / "classify" / "wheat_pest_disease_yolo11s_cls-3" / "weights" / "best.pt"
MODEL_RUN_DIR = BASE_DIR / "runs" / "classify" / "wheat_pest_disease_yolo11s_cls-3"
TEST_DATASET_DIR = BASE_DIR / "datasets" / "wheat_pest_disease_cls" / "test"

BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "wheat_ai.db"
UPLOAD_DIR = BACKEND_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
IMG_SIZE = 224

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"


def load_training_summary() -> dict[str, Any]:
    """Read verified training metrics from the existing YOLO11s-cls run directory."""
    summary: dict[str, Any] = {
        "architecture": "Ultralytics YOLO11s-cls",
        "task": "Image Classification (15 classes)",
        "localization_supported": False,
        "checkpoint_path": str(MODEL_PATH),
        "input_size": IMG_SIZE,
        "num_classes": 15,
        "epochs_trained": 40,
        "best_val_top1": 0.93,
        "reported_test_top1": 0.916,
        "reported_test_top5": 0.9733,
        "reported_test_images": 750,
    }
    csv_path = MODEL_RUN_DIR / "results.csv"
    if csv_path.exists():
        try:
            with csv_path.open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            if rows:
                summary["epochs_trained"] = len(rows)
                best_top1 = max(float(r.get("metrics/accuracy_top1", 0) or 0) for r in rows)
                best_top5 = max(float(r.get("metrics/accuracy_top5", 0) or 0) for r in rows)
                summary["best_val_top1"] = round(best_top1, 4)
                summary["best_val_top5"] = round(best_top5, 4)
                summary["last_epoch_val_top1"] = round(float(rows[-1].get("metrics/accuracy_top1", 0) or 0), 4)
        except Exception:
            pass
    return summary


# Verified baseline agronomy metadata per trained class.
# Note: Never invent specific pesticide dosages or spray schedules here.
CLASS_CATALOG: dict[str, dict[str, Any]] = {
    "Aphid": {
        "category": "pest",
        "scientific_name": "Sitobion avenae / Rhopalosiphum padi / Schizaphis graminum",
        "common_aliases": ["Wheat aphid", "Greenbug", "Grain aphid"],
        "search_query": "wheat aphid management ICAR IIWBR India KVK",
        "wiki_title": "Aphid",
        "short_explanation": "Sap-sucking insects that colonize wheat leaves, stems, and developing ears, weakening plants and excreting honeydew.",
        "symptoms": [
            "Clusters of small soft-bodied green, yellow, or dark insects on leaves and earheads.",
            "Yellowing, curling, or stunting of young leaves and reduced grain filling.",
            "Sticky honeydew on foliage that can encourage black sooty mold.",
        ],
        "crop_impact": "Heavy infestations during booting to grain-filling can cause shriveled grain, yield loss, and transmission of Barley Yellow Dwarf Virus.",
        "immediate_steps": [
            "Scout 10–15 randomly selected tillers across the field to check colony density and natural enemies like ladybird beetles.",
            "Avoid unnecessary broad-spectrum sprays if beneficial predators (coccinellids, syrphids) are actively suppressing aphids.",
        ],
        "cultural_ipm": [
            "Follow timely sowing windows recommended for your agro-climatic zone.",
            "Avoid excessive nitrogen fertilization, which creates succulent growth attractive to aphids.",
            "Conserve natural predators such as ladybird beetles, lacewings, and parasitic wasps.",
        ],
        "prevention": [
            "Monitor field margins and early-sown patches weekly from tillering through milking stage.",
            "Control volunteer cereals and grassy weeds around bunds before sowing.",
        ],
        "chemical_guidance": "Chemical intervention should only follow local Economic Threshold Levels (ETL) confirmed by your nearest KVK or State Agriculture Department. Systemic insecticides registered for wheat aphids under CIB&RC guidelines (such as imidacloprid or thiamethoxam formulations where locally approved) require exact label-rate confirmation.",
        "safety_precautions": [
            "Do not guess dosages; follow the approved product label and local KVK recommendation.",
            "Wear protective gloves, mask, and eye protection during any spray operation and avoid spraying during peak pollinator activity or high winds.",
            "Rotate modes of action if repeat intervention is advised by an agronomist.",
        ],
    },
    "Black Rust": {
        "category": "disease",
        "scientific_name": "Puccinia graminis f. sp. tritici",
        "common_aliases": ["Stem rust", "Black stem rust"],
        "search_query": "wheat stem rust black rust Puccinia graminis ICAR IIWBR management",
        "wiki_title": "Stem_rust",
        "short_explanation": "A destructive fungal rust affecting wheat stems, leaf sheaths, and spikes with raised dark reddish-brown to black pustules.",
        "symptoms": [
            "Elongated, ragged pustules (uredinia) rupturing the epidermis on stems, leaf sheaths, and leaves.",
            "Powdery brick-red spores early in infection that turn dark brown to black later in the season.",
            "Weakened stems prone to lodging and severely shriveled grain.",
        ],
        "crop_impact": "One of the highest-risk wheat diseases; severe outbreaks can cause lodging and major yield loss if susceptible varieties are affected early.",
        "immediate_steps": [
            "Inspect surrounding plots immediately and report suspected stem rust outbreaks to your local KVK or State Agriculture officer.",
            "Assess crop growth stage and severity across the field before deciding on fungicide protection.",
        ],
        "cultural_ipm": [
            "Plant rust-resistant wheat varieties recommended by ICAR-IIWBR and your State Agricultural University.",
            "Destroy volunteer wheat plants and green bridges during the off-season.",
            "Avoid overly dense canopy and excess nitrogen that prolong surface moisture.",
        ],
        "prevention": [
            "Diversify cultivars across fields rather than relying on a single susceptible variety.",
            "Scout fields regularly during warm, humid conditions from stem elongation onward.",
        ],
        "chemical_guidance": "Where fungicide protection is advised by extension authorities for susceptible crops, triazole or strobilurin+triazole fungicides (e.g., propiconazole or tebuconazole formulations approved for wheat rusts) are used as foliar sprays. Exact dosage, dilution, and pre-harvest interval must be verified with local KVK/CIB&RC label guidance.",
        "safety_precautions": [
            "Observe pre-harvest intervals strictly and avoid spraying close to harvest.",
            "Wear full personal protective equipment and follow label safety instructions.",
            "Alternate fungicide FRAC groups across sprays to delay resistance.",
        ],
    },
    "Blast": {
        "category": "disease",
        "scientific_name": "Magnaporthe oryzae pathotype Triticum",
        "common_aliases": ["Wheat blast", "Ear blast"],
        "search_query": "wheat blast Magnaporthe oryzae Triticum ICAR management",
        "wiki_title": "Wheat_blast",
        "short_explanation": "A serious fungal disease primarily targeting wheat spikes (heads), causing partial or complete bleaching above the point of infection.",
        "symptoms": [
            "Bleached, straw-colored spikelets above a dark necrotic lesion on the rachis while lower spikelets remain green.",
            "Grayish sporulation at the base of infected spikelets under warm, humid weather.",
            "Shriveled, lightweight, or empty grains in affected heads.",
        ],
        "crop_impact": "Head infection at heading or flowering can cause rapid and severe yield loss and seed-borne spread.",
        "immediate_steps": [
            "Immediately notify local agricultural authorities / KVK if wheat blast symptoms appear, especially in warm, humid eastern plains.",
            "Do not save grain from infected fields as seed for the next season.",
        ],
        "cultural_ipm": [
            "Use certified, disease-free seed and resistant/tolerant varieties advised by ICAR-IIWBR.",
            "Adjust sowing dates where recommended to avoid warm rainy spells at heading.",
            "Deep-bury or safely manage crop residues and eliminate grassy alternate hosts.",
        ],
        "prevention": [
            "Quarantine and inspect seed lots; avoid moving seed from blast-affected zones.",
            "Practice crop rotation with non-host crops.",
        ],
        "chemical_guidance": "Chemical control of wheat blast on spikes has limited efficacy once bleaching occurs. Consult ICAR/SAU or State Agriculture advisories immediately for approved seed treatments or preventive heading-stage options rather than applying unverified sprays.",
        "safety_precautions": [
            "Never apply unverified fungicide mixes or exceed label rates.",
            "Sanitize harvesting equipment moving out of suspect fields to limit spore spread.",
        ],
    },
    "Brown Rust": {
        "category": "disease",
        "scientific_name": "Puccinia triticina",
        "common_aliases": ["Leaf rust", "Orange leaf rust"],
        "search_query": "wheat brown rust leaf rust Puccinia triticina ICAR IIWBR management",
        "wiki_title": "Wheat_leaf_rust",
        "short_explanation": "A widespread fungal disease producing small, scattered orange-brown pustules mainly on the upper surface of wheat leaves.",
        "symptoms": [
            "Small, round to oval orange-brown uredinial pustules scattered irregularly on upper leaf surfaces.",
            "Pustules do not usually coalesce into stripes (unlike yellow rust) and leave little tearing of epidermis.",
            "Premature leaf drying and reduced photosynthetic area.",
        ],
        "crop_impact": "Reduces kernel weight and grain quality when flag leaves are heavily infected before grain filling completes.",
        "immediate_steps": [
            "Check the flag leaf and upper canopy across the field to estimate severity.",
            "Confirm variety resistance status and consult your local KVK for threshold-based action.",
        ],
        "cultural_ipm": [
            "Adopt region-recommended leaf-rust-resistant wheat cultivars.",
            "Ensure balanced N-P-K fertilization and avoid excessive late nitrogen.",
            "Eliminate volunteer wheat plants that carry inoculum between seasons.",
        ],
        "prevention": [
            "Sow within the optimal recommended window for your district.",
            "Perform weekly scouting from booting through grain filling during moderate temperatures (15–25°C).",
        ],
        "chemical_guidance": "When disease severity threatens the flag leaf on susceptible varieties, locally approved triazole or strobilurin fungicides (such as propiconazole or tebuconazole formulations registered for wheat rusts) may be recommended by SAU/KVK experts. Always confirm exact label rates and waiting periods locally.",
        "safety_precautions": [
            "Verify crop growth stage and pre-harvest interval before spraying.",
            "Use calibrated nozzles and appropriate PPE; rotate fungicide chemistries.",
        ],
    },
    "Common Root Rot": {
        "category": "disease",
        "scientific_name": "Bipolaris sorokiniana / Fusarium spp.",
        "common_aliases": ["Crown and root rot", "Dryland root rot"],
        "search_query": "wheat common root rot Bipolaris sorokiniana ICAR management",
        "wiki_title": "Common_root_rot",
        "short_explanation": "A soil- and residue-borne fungal complex attacking the subcrown internode, crown, and roots of wheat plants.",
        "symptoms": [
            "Dark brown to black discoloration on the subcrown internode, lower stem base, and roots.",
            "Stunted plants, reduced tillering, premature yellowing, and scattered 'whiteheads' under moisture stress.",
            "Plants pull out easily from soil with poorly developed or rotted root systems.",
        ],
        "crop_impact": "Impairs water and nutrient uptake, causing thin stands and heightened losses under drought or heat stress.",
        "immediate_steps": [
            "Uproot a few symptomatic plants gently and inspect the subcrown internode and crown tissue.",
            "Avoid water stress by scheduling timely light irrigation where irrigation is available.",
        ],
        "cultural_ipm": [
            "Rotate wheat with non-cereal crops (pulses, oilseeds) to break soil pathogen buildup.",
            "Use healthy, plump seed and sow at recommended depth (avoid overly deep sowing).",
            "Maintain balanced soil fertility (especially phosphorus and potassium) and manage crop residue.",
        ],
        "prevention": [
            "Adopt recommended seed treatment practices prior to sowing.",
            "Avoid continuous wheat-after-wheat cropping in root-rot-prone fields.",
        ],
        "chemical_guidance": "Foliar sprays are ineffective against root rot. Management relies on crop rotation, optimal sowing depth, moisture management, and approved pre-sowing fungicidal or biological (e.g., Trichoderma) seed treatments verified with your local SAU or KVK.",
        "safety_precautions": [
            "Handle treated seeds with gloves and never use treated seed for food or animal feed.",
            "Confirm biological/chemical seed treatment compatibility with local extension guidance.",
        ],
    },
    "Fusarium Head Blight": {
        "category": "disease",
        "scientific_name": "Fusarium graminearum",
        "common_aliases": ["Head scab", "Ear blight", "FHB"],
        "search_query": "Fusarium head blight wheat scab ICAR management India",
        "wiki_title": "Fusarium_head_blight",
        "short_explanation": "A fungal disease infecting wheat heads during flowering, causing bleached spikelets and potential mycotoxin (DON) contamination.",
        "symptoms": [
            "Prematurely bleached or straw-colored spikelets on part or all of the wheat head.",
            "Pinkish-orange salmon-colored fungal spore masses along spikelet margins in humid weather.",
            "Shriveled, chalky, lightweight ('tombstone') kernels inside affected spikelets.",
        ],
        "crop_impact": "Severely lowers yield and grain quality, and can produce mycotoxins (such as deoxynivalenol/DON) making grain unsafe if unmanaged.",
        "immediate_steps": [
            "Inspect multiple heads across the field; keep heavily infected grain lots separate at harvest.",
            "Consult local KVK or grain quality labs if widespread head bleaching occurred before using grain for food, feed, or seed.",
        ],
        "cultural_ipm": [
            "Rotate wheat with broadleaf crops rather than planting directly into maize or sorghum residue.",
            "Incorporate or manage infected crop residue and avoid overhead irrigation during flowering.",
            "Grow moderately resistant varieties and stagger planting/maturity where feasible.",
        ],
        "prevention": [
            "Prevent inoculum carryover by avoiding wheat-maize continuous zero-till without residue management in humid regions.",
            "Monitor humidity and rainfall forecasts around anthesis (flowering).",
        ],
        "chemical_guidance": "Preventive fungicide protection, if locally recommended for high-risk flowering conditions, is only effective at early anthesis and typically uses approved triazole actives (such as tebuconazole or metconazole/prothioconazole where registered). Spraying after symptoms appear does not cure infected heads. Confirm approved products and rates with local authorities.",
        "safety_precautions": [
            "Never mix infected grain with clean grain; test suspected grain for mycotoxins before consumption or livestock feeding.",
            "Follow label pre-harvest intervals and PPE requirements strictly.",
        ],
    },
    "Healthy": {
        "category": "healthy",
        "scientific_name": "Triticum aestivum (Healthy)",
        "common_aliases": ["Healthy wheat", "No disease or pest detected"],
        "search_query": "wheat good agricultural practices ICAR IIWBR India",
        "wiki_title": "Wheat",
        "short_explanation": "The uploaded wheat sample shows healthy foliage/tissue with no clear visual signature of the 14 trained pests or diseases.",
        "symptoms": [
            "Uniform green foliage without rust pustules, necrotic blotches, powdery patches, or visible insect colonies.",
            "Normal leaf vigor and intact tissue structure in the inspected area.",
        ],
        "crop_impact": "Healthy canopy supports optimal photosynthesis, tiller survival, and grain filling.",
        "immediate_steps": [
            "No curative pesticide or fungicide treatment is needed based on this sample.",
            "Continue routine field scouting across multiple corners and inner rows of the plot.",
        ],
        "cultural_ipm": [
            "Follow balanced irrigation at critical stages (crown root initiation, tillering, jointing, flowering, milking).",
            "Apply recommended split nitrogen and soil-test-based phosphorus/potassium.",
            "Keep field bunds free of weeds that harbor aphids, mites, or rust inoculum.",
        ],
        "prevention": [
            "Re-check leaves, stems, and earheads after sudden temperature shifts, rain, or high humidity.",
            "Photograph any unusual spots across different parts of the field to catch early localized patches.",
        ],
        "chemical_guidance": "No chemical treatment required for healthy plants. Avoid prophylactic pesticide applications to protect beneficial insects and reduce cost.",
        "safety_precautions": [
            "Remember this model classifies the single uploaded image only; inspect other parts of the field (lower leaves, roots, heads) before ruling out localized issues.",
        ],
    },
    "Leaf Blight": {
        "category": "disease",
        "scientific_name": "Bipolaris sorokiniana / Alternaria triticina",
        "common_aliases": ["Spot blotch", "Helminthosporium leaf blight", "Foliar blight"],
        "search_query": "wheat spot blotch leaf blight Bipolaris sorokiniana ICAR IIWBR management",
        "wiki_title": "Spot_blotch_(wheat)",
        "short_explanation": "A major foliar fungal disease (especially in warm, humid wheat zones) causing dark brown elongated lesions that coalesce and blight leaves.",
        "symptoms": [
            "Small dark brown oval-to-oblong lesions on lower leaves that enlarge and merge into irregular blighted patches.",
            "Often bordered by a narrow yellow chlorotic halo; leaves dry prematurely from tip or base.",
            "Severe infection progresses upward onto the flag leaf and spikes ('black point' on grain).",
        ],
        "crop_impact": "Major yield limiter in warm, humid wheat belts (e.g., eastern Gangetic plains), reducing grain number and 1000-grain weight.",
        "immediate_steps": [
            "Check whether lesions are progressing from lower leaves toward the flag leaf.",
            "Avoid moisture/nutrient stress and consult local KVK regarding variety susceptibility.",
        ],
        "cultural_ipm": [
            "Sow tolerant/resistant cultivars recommended for warm, humid regions.",
            "Avoid late sowing and apply balanced nitrogen and potassium (potassium deficiency worsens spot blotch).",
            "Practice crop rotation and manage infected stubble.",
        ],
        "prevention": [
            "Use healthy treated seed to reduce seed-borne inoculum.",
            "Maintain adequate spacing and balanced nutrition to support leaf vigor.",
        ],
        "chemical_guidance": "If flag-leaf protection is needed in high-severity fields, extension services commonly evaluate triazole or strobilurin-based foliar fungicides (e.g., propiconazole or azoxystrobin+tebuconazole formulations where approved for wheat leaf blight). Confirm exact product registration and dosage with your KVK.",
        "safety_precautions": [
            "Follow approved label rates, spray volume, and pre-harvest interval.",
            "Rotate fungicide classes to prevent resistance buildup in Bipolaris populations.",
        ],
    },
    "Mildew": {
        "category": "disease",
        "scientific_name": "Blumeria graminis f. sp. tritici",
        "common_aliases": ["Powdery mildew"],
        "search_query": "wheat powdery mildew Blumeria graminis ICAR management India",
        "wiki_title": "Powdery_mildew",
        "short_explanation": "A fungal disease forming white-to-gray powdery patches on leaves, sheaths, and heads under cool, humid, shaded canopy conditions.",
        "symptoms": [
            "Fluffy white to light gray powdery fungal growth on upper leaf surfaces and lower leaf sheaths.",
            "Older colonies turn dull gray-brown and may show tiny black specks (chasmothecia).",
            "Affected leaves turn yellow and dry prematurely.",
        ],
        "crop_impact": "Reduces photosynthetic efficiency, tiller survival, and grain size when canopy infection reaches upper leaves.",
        "immediate_steps": [
            "Inspect dense, shaded patches and northern/foothill field sections for spread toward the upper canopy.",
            "Check nitrogen levels and avoid over-irrigation that keeps canopy humidity high.",
        ],
        "cultural_ipm": [
            "Grow powdery-mildew-resistant wheat varieties recommended for hilly and northern plains zones.",
            "Avoid excessive seeding rates and high nitrogen doses that create overly dense canopies.",
            "Destroy volunteer wheat and manage crop residue after harvest.",
        ],
        "prevention": [
            "Ensure balanced fertilization and proper row spacing for air circulation.",
            "Scout early during cool, cloudy, humid weather.",
        ],
        "chemical_guidance": "If infection threatens upper leaves on susceptible cultivars, locally approved sulfur or triazole fungicides recommended by State Agricultural Universities/KVKs may be considered. Do not apply sulfur in extreme heat; confirm exact approved formulation and rate locally.",
        "safety_precautions": [
            "Use protective eyewear and mask when handling wettable powders or sprays.",
            "Follow pre-harvest intervals and rotate FRAC fungicide groups.",
        ],
    },
    "Mite": {
        "category": "pest",
        "scientific_name": "Aceria tosichella / Petrobia latens",
        "common_aliases": ["Wheat curl mite", "Brown wheat mite"],
        "search_query": "wheat mite brown wheat mite Petrobia latens Aceria tosichella ICAR management",
        "wiki_title": "Wheat_curl_mite",
        "short_explanation": "Minute sap-feeding arachnid pests that cause leaf curling, silvering, or bronzing, and can vector viral diseases.",
        "symptoms": [
            "Tightly curled or rolled leaf edges ('trapped' leaves/heads) or fine yellowish-silver stippling and bronzing.",
            "Plants appear drought-stressed despite adequate soil moisture, especially in dry warm spells.",
            "Tiny mites require a 10x–20x hand lens to confirm on leaf surfaces or inside curled whorls.",
        ],
        "crop_impact": "Reduces vigor and yield under dry conditions; wheat curl mite can transmit Wheat Streak Mosaic Virus.",
        "immediate_steps": [
            "Verify mite presence with a magnifying hand lens before treating, as symptoms can mimic drought or herbicide injury.",
            "Provide timely irrigation if dry stress is worsening brown wheat mite damage.",
        ],
        "cultural_ipm": [
            "Eliminate volunteer wheat and grassy weeds at least 2–3 weeks before sowing to break the green bridge.",
            "Avoid early sowing in mite-endemic dryland areas and maintain proper soil moisture.",
        ],
        "prevention": [
            "Control off-season grass hosts along field edges.",
            "Monitor dryland or rainfed plots closely during prolonged dry, warm periods.",
        ],
        "chemical_guidance": "Standard broad-spectrum insecticides often fail against mites and can worsen outbreaks by killing predatory mites. Only use an approved miticide/acaricide when confirmed by a local KVK or entomologist with exact label guidance.",
        "safety_precautions": [
            "Confirm whether the pest is truly a mite (not aphid or drought stress) before spraying.",
            "Follow acaricide label safety, PPE, and waiting-period instructions carefully.",
        ],
    },
    "Septoria": {
        "category": "disease",
        "scientific_name": "Zymoseptoria tritici / Parastagonospora nodorum",
        "common_aliases": ["Septoria tritici blotch", "Septoria leaf blotch", "STB"],
        "search_query": "wheat Septoria tritici blotch Zymoseptoria management ICAR",
        "wiki_title": "Zymoseptoria_tritici",
        "short_explanation": "A rain-splashed fungal leaf blotch disease causing irregular tan-to-brown lesions studded with tiny black fruiting bodies (pycnidia).",
        "symptoms": [
            "Irregular oval or elongated tan/light-brown lesions restricted partly by leaf veins.",
            "Distinctive tiny black pepper-like dots (pycnidia) visible inside mature lesions (best seen with a hand lens).",
            "Disease moves upward from lower leaves via rain splash.",
        ],
        "crop_impact": "Can cause substantial leaf senescence and yield loss in cool, wet, rainy seasons if upper leaves are affected.",
        "immediate_steps": [
            "Check lesions with a hand lens for tiny black pycnidia to distinguish Septoria from Tan spot or physiological leaf spots.",
            "Monitor weather forecasts for prolonged rain that accelerates upward splash.",
        ],
        "cultural_ipm": [
            "Rotate wheat with non-cereal crops and manage infected wheat stubble.",
            "Plant varieties with improved Septoria tolerance and avoid excessively early sowing.",
        ],
        "prevention": [
            "Reduce surface stubble inoculum in fields with prior severe blotch.",
            "Scout lower leaves at stem elongation before rain events.",
        ],
        "chemical_guidance": "Where fungicide protection of the flag leaf is warranted by local extension advisories, approved triazole, SDHI, or multi-site protectant programs are used strictly per local registration and resistance-management rules. Verify exact options with your local SAU/KVK.",
        "safety_precautions": [
            "Never rely solely on single-site fungicides repeatedly due to high resistance risk in Zymoseptoria tritici.",
            "Follow PPE and pre-harvest interval guidelines.",
        ],
    },
    "Smut": {
        "category": "disease",
        "scientific_name": "Ustilago tritici",
        "common_aliases": ["Loose smut of wheat"],
        "search_query": "wheat loose smut Ustilago tritici ICAR IIWBR management",
        "wiki_title": "Loose_smut_of_wheat",
        "short_explanation": "A seed-borne fungal disease that replaces wheat spikelets with masses of dark brown-black powdery spores at heading.",
        "symptoms": [
            "Infected heads emerge slightly early and are completely transformed into dark olive-black powdery spore masses.",
            "Spores blow away in the wind, leaving behind a bare central rachis.",
            "Infected plants look normal until heading.",
        ],
        "crop_impact": "Every infected head produces zero grain and releases spores that infect nearby healthy flowering heads inside the seed embryo for next season.",
        "immediate_steps": [
            "Carefully cover smutted heads with a paper/polythene bag before spores disperse, pull out infected plants, and destroy them away from the field.",
            "Do NOT save seed from a field showing loose smut.",
        ],
        "cultural_ipm": [
            "Always plant certified disease-free seed.",
            "Rogue and safely destroy smutted tillers early before wind dispersal.",
            "Use solar seed treatment or hot-water treatment only per standardized SAU protocols.",
        ],
        "prevention": [
            "Pre-sowing systemic seed treatment (e.g., carboxin or tebuconazole seed-dressing formulations recommended by ICAR/SAU) is the primary control for next season's crop.",
        ],
        "chemical_guidance": "Foliar sprays during the growing season DO NOT control loose smut because the fungus lives inside the seed embryo. Control must be applied before sowing using certified seed and approved systemic seed-treatment formulations per KVK/CIB&RC label directions.",
        "safety_precautions": [
            "Wear gloves and dust mask when treating seed; keep treated seed strictly separate from food and livestock feed.",
        ],
    },
    "Stem fly": {
        "category": "pest",
        "scientific_name": "Atherigona spp. / Chlorops spp.",
        "common_aliases": ["Wheat shoot fly", "Wheat stem fly"],
        "search_query": "wheat stem fly shoot fly Atherigona management ICAR India",
        "wiki_title": "Atherigona",
        "short_explanation": "A dipteran fly whose maggot bores into young wheat shoots or stems, severing the central growing point and causing 'deadhearts'.",
        "symptoms": [
            "Yellowing and drying of the central shoot ('deadheart') in seedlings or young tillers while outer leaves stay green.",
            "Dead central shoot pulls out easily and shows internal feeding damage or a small maggot at the base.",
            "Stunted growth or white empty ears if stems are bored later.",
        ],
        "crop_impact": "Early seedling damage reduces plant stand and productive tillers, especially in very early- or very late-sown plots.",
        "immediate_steps": [
            "Pull affected central shoots gently and split the stem base to confirm maggot/tunneling damage.",
            "Check stand density; healthy neighboring tillers can partially compensate if damage is mild.",
        ],
        "cultural_ipm": [
            "Sow within the recommended planting window to avoid peak fly activity.",
            "Use slightly higher seed rate only if recommended locally in endemic pockets, and remove/destroy early deadhearts.",
            "Ensure balanced nutrition and timely first irrigation to help seedlings outgrow early injury.",
        ],
        "prevention": [
            "Practice clean cultivation and destroy off-season grassy hosts.",
            "Consult local KVK on tolerant varieties and seed-treatment practices in shoot-fly-prone districts.",
        ],
        "chemical_guidance": "Once maggots are inside the stem, contact foliar sprays have limited reach. Any granular or systemic seed/soil intervention must be confirmed with your State Agriculture Department or KVK according to CIB&RC approvals.",
        "safety_precautions": [
            "Do not apply unapproved soil insecticides; follow strict PPE and waiting-period instructions.",
        ],
    },
    "Tan spot": {
        "category": "disease",
        "scientific_name": "Pyrenophora tritici-repentis",
        "common_aliases": ["Yellow leaf spot"],
        "search_query": "wheat tan spot Pyrenophora tritici-repentis management ICAR",
        "wiki_title": "Tan_spot",
        "short_explanation": "A residue-borne fungal leaf disease producing lens-shaped tan necrotic spots with a small dark center and yellow halo.",
        "symptoms": [
            "Small dark brown flecks expanding into lens- or diamond-shaped tan lesions.",
            "Characteristic dark brown dot at the lesion center surrounded by a distinct yellow chlorotic border.",
            "Lesions coalesce into large tan blighted areas on lower and middle leaves.",
        ],
        "crop_impact": "Reduces active green leaf area and kernel weight, especially in continuous wheat under retained surface straw.",
        "immediate_steps": [
            "Examine spots for the classic dark pinpoint center + tan oval + yellow halo.",
            "Assess how far symptoms have progressed up the canopy toward the flag leaf.",
        ],
        "cultural_ipm": [
            "Rotate wheat with non-host crops (pulses, oilseeds) for at least 1–2 seasons.",
            "Manage or decompose infected wheat straw before the next wheat crop.",
            "Grow cultivars with better tan spot resistance.",
        ],
        "prevention": [
            "Use clean, good-quality seed and avoid continuous wheat-on-wheat residue retention in affected fields.",
        ],
        "chemical_guidance": "Where severe infection threatens upper leaves on susceptible crops, approved triazole or strobilurin+triazole foliar fungicides may be advised by local agricultural extension services. Verify exact approved product, timing, and rate locally.",
        "safety_precautions": [
            "Follow product label directions, PPE, and pre-harvest interval; rotate fungicide modes of action.",
        ],
    },
    "Yellow Rust": {
        "category": "disease",
        "scientific_name": "Puccinia striiformis f. sp. tritici",
        "common_aliases": ["Stripe rust"],
        "search_query": "wheat yellow rust stripe rust Puccinia striiformis ICAR IIWBR management India",
        "wiki_title": "Wheat_yellow_rust",
        "short_explanation": "A cool-weather fungal rust causing bright yellow-orange powdery pustules arranged in long narrow stripes along leaf veins.",
        "symptoms": [
            "Bright yellow to orange-yellow pustules aligned in distinct parallel stripes between leaf veins.",
            "Yellow spore dust easily rubs off onto fingers or white paper when brushed.",
            "Leaves dry prematurely and glumes/spikes may show yellow spores in severe outbreaks.",
        ],
        "crop_impact": "Major threat in northern and north-western Indian wheat belts (Punjab, Haryana, HP, J&K, Uttarakhand, western UP); early outbreaks can cause severe yield loss.",
        "immediate_steps": [
            "Isolate hotspots early; avoid walking through infected patches into clean fields as spores spread on clothing.",
            "Contact your nearest KVK or State Agriculture Department promptly to verify local pathotype advisories.",
        ],
        "cultural_ipm": [
            "Plant ICAR-IIWBR recommended yellow-rust-resistant cultivars suited to NWPZ/NHZ.",
            "Destroy volunteer wheat plants in foothills/plains during off-season.",
            "Maintain balanced nitrogen application.",
        ],
        "prevention": [
            "Scout fields regularly from January–March (or cool morning-dew periods) especially in shaded pockets and along field borders.",
            "Avoid planting highly susceptible legacy varieties in rust-prone corridors.",
        ],
        "chemical_guidance": "In India, State Agriculture Departments and ICAR-IIWBR advise targeted foliar fungicide protection (such as approved propiconazole or tebuconazole formulations) on affected hotspots to halt spread when detected early. Confirm exact approved product, dilution, and timing with your local KVK.",
        "safety_precautions": [
            "Wear protective clothing, mask, and gloves; wash equipment and clothes after scouting infected zones.",
            "Respect pre-harvest intervals and rotate FRAC groups if a follow-up spray is recommended.",
        ],
    },
}


def build_platform_links(predicted_class: str, state: str = "", district: str = "") -> list[dict[str, str]]:
    """Build direct, pre-filled links to trustworthy online agricultural portals & advisory channels."""
    from urllib.parse import quote_plus

    meta = CLASS_CATALOG.get(predicted_class, {})
    sci = meta.get("scientific_name", "")
    query = f"wheat {predicted_class} {sci} management India ICAR KVK".strip()
    q_enc = quote_plus(query)
    cls_enc = quote_plus(f"wheat {predicted_class}")
    loc_suffix = f" {state} {district}".strip()
    loc_enc = quote_plus(f"wheat {predicted_class} management{loc_suffix}")

    return [
        {
            "name": "ICAR / IIWBR Portal Search",
            "category": "Indian Research",
            "description": "Search ICAR & Indian Institute of Wheat and Barley Research guidance",
            "url": f"https://www.google.com/search?q={quote_plus('site:icar.org.in OR site:iiwbr.icar.gov.in wheat ' + predicted_class)}",
        },
        {
            "name": "KVK & State Agri Extension",
            "category": "Local Extension",
            "description": "Find Krishi Vigyan Kendra & State Agriculture advisories",
            "url": f"https://www.google.com/search?q={quote_plus('site:kvk.icar.gov.in OR site:agritech.tnau.ac.in OR site:farmer.gov.in wheat ' + predicted_class + loc_suffix)}",
        },
        {
            "name": "CABI PlantwisePlus Knowledge Bank",
            "category": "Global IPM",
            "description": "Peer-reviewed pest and disease factsheets & IPM management",
            "url": f"https://plantwiseplusknowledgebank.org/action/doSearch?AllField={cls_enc}",
        },
        {
            "name": "EPPO Global Database",
            "category": "Plant Health",
            "description": "Official pathogen taxonomy, biology, and phytosanitary datasheets",
            "url": f"https://gd.eppo.int/search?k={cls_enc}",
        },
        {
            "name": "Google Scholar",
            "category": "Research Papers",
            "description": "Scientific studies and threshold trials on this wheat condition",
            "url": f"https://scholar.google.com/scholar?q={q_enc}",
        },
        {
            "name": "Field Identification Videos",
            "category": "Visual Guide",
            "description": "Extension videos for field confirmation and management",
            "url": f"https://www.youtube.com/results?search_query={loc_enc}",
        },
    ]
