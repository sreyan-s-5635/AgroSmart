# KisanMitra - Smart Farming Mini Project
Flask + SQLite + TensorFlow CNN + scikit-learn. All prices in INR (₹). English / Hindi / Marathi.

## Run
    pip install -r requirements.txt
    python app.py            # http://127.0.0.1:5000   (register with ADMIN_PHONE, default 9999999999, to get the Admin panel)
Optional keys (see .env.example): OPENWEATHER_KEY, DATA_GOV_API_KEY, RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET.
Copy `.env.example` to `.env` and add local credentials; `.env` is ignored by Git and loaded automatically. Online checkout creates Razorpay orders on the server and verifies the payment signature before placing the order. Test with Razorpay Test Mode credentials before switching to live keys.
If you used an older version, delete agro.db first.

### OpenWeather setup
Create a free API key at https://openweathermap.org/api, then add it to `.env`:

    OPENWEATHER_KEY=your_api_key

Restart `python app.py` after changing `.env`. Weather data is displayed on the dashboard and the Farm page's "Fill from live weather" button fills temperature and humidity. GPS coordinates are used when available; otherwise the app falls back to the entered village name.

## Password recovery and farm location
Password recovery sends a 6-digit OTP through Twilio. Configure `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM_NUMBER` in the app environment. Codes expire after 5 minutes and are limited to 5 attempts, with a 60-second resend cooldown.

Farm location dropdowns use the bundled GeoNames India extract at `data/geonames-IN.zip`; no account or API key is required. It is CC-BY 4.0 data from [GeoNames](https://www.geonames.org/), with state → district → taluka → populated-place choices. This extract currently contains 763 districts, 6,891 talukas, and about 542,000 populated-place records; 124 talukas have no village records in this source. GeoNames is community maintained and can omit or misclassify local villages, so missing places can be entered manually. The GPS button uses browser location permission and OpenStreetMap reverse geocoding to fill location names and coordinates.

GPS does not retrieve a 7/12 extract. That requires an authorized integration with the relevant Maharashtra land-record service and parcel identifiers; use the official portal to obtain the record.

## Leaf disease CNN (included: `model/plant_cnn.keras`)
The app enables diagnosis only for crops with both healthy and diseased labels in the model: Apple, Bell pepper, Cherry, Peach, Strawberry, Tomato, Potato, Grapes, and Maize. Other crops remain visible but disabled until labeled disease images are available; the app does not invent a result for them.

To fine-tune the included model with field photos:

    python download_plantdoc.py
    python fine_tune_cnn.py 15

The fine-tuning command starts from the included PlantVillage model, uses PlantDoc's labeled training images, and reports accuracy on PlantDoc's held-out test split. For a full from-scratch training run, download both datasets and run `python train_cnn.py dataset 30`; `python download_plantvillage.py 99999` fetches the full PlantVillage image set instead of its default 300 images per class.

    python download_plantvillage.py 300
    python download_plantdoc.py
    python train_cnn.py dataset 30

Sources: [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) (CC BY-SA 3.0) and [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) (CC BY 4.0). Retain source attribution and license terms when redistributing data or trained model files. PlantVillage images are mostly lab-style and PlantDoc is small; real-field accuracy can be lower than validation accuracy. Diagnosis should be confirmed by a local agricultural expert.

## Products
catalog.py: 40 agro inputs (brand, company, content, pack, dose, use, ₹ price). Details are indicative - verify against the pack label
and your dealer. Pack images are generated illustrations (make_images.py). For real photos, save static/products/<id>.jpg.

## Flow
Login -> Farm details -> Dashboard -> Crop recommendation (Random Forest + rules + mandi price) -> Disease check (leaf photo -> disease, advice,
fertilizer/NPK/hormone/water, recommended branded products) -> Shop -> Cart (COD / Razorpay) -> Orders -> Admin.
