# 🌱 EcoScepter

Hey there! Welcome to **EcoScepter**.

Before you look at the code, I want to be super honest with you about how this was made. This whole project was heavily **vibe-coded**. I didn't make a big plan or write strict tests. Instead, I just worked with AI to quickly test one main idea and soon it became a big and interesting project. the underlying idea is entirely my approach:

> **Can we accurately check plant health over time using satellite pictures?**

The answer is yes, and this project proves it! But because it was thrown together so fast, the code is a bit messy. It does exactly what it was meant to do, but it's definitely not ready for professional use.

---

## 🛰️ How It Actually Works (The Science)

EcoScepter works in two main stages: grabbing the data from space, and analyzing it on your computer. 

We don't just look at normal photos. We need special invisible light (like Near-Infrared and Shortwave-Infrared) to actually measure how healthy plants are and if they contain water. 

**The Pipeline:**
1. **Google Earth Engine (The Cloud):** We use Google's servers to sift through thousands of Sentinel-2 satellite images. It automatically strips away clouds, removes haze, and stitches together the cleanest possible picture for a specific time of year.
2. **EcoScepter App (Local):** You feed those clean images into this app. It does the math to highlight vegetation (using an index called NDVI), spots water (MNDWI), and tracks exactly what changed between different years (like deforestation or new plant growth).

---

## 🌍 Step 1: Getting Your Data (Google Earth Engine)

You can't just upload standard `.jpg` photos to this app; you need proper multi-band `.tif` files. I've included a script named `export.js` to do all the heavy lifting for you. 

Here is exactly how to get your data:

1. **Go to Google Earth Engine:** Open your browser and go to the [GEE Code Editor](https://code.earthengine.google.com/) (you'll need a free Google account).
2. **Paste the Code:** Open the `export.js` file from this project, copy all the code, and paste it into the big middle text box in the GEE Code Editor.
3. **Pick Your Location:** Look near the top of the code for a line that says `var selectedAOI = 'miombo';`. You can change `'miombo'` to any of the other pre-set locations listed in the code (like `'amazon'`, `'serengeti'`, or `'kakki'`), or add your own map coordinates!
4. **Run It:** Click the **"Run"** button at the top. 
5. **Export to Drive:** Look at the top right of your screen for the **"Tasks"** tab. You will see a list of images ready to be saved. Click **"Run"** next to each one to send them straight to your Google Drive.
6. **Download:** Go to your Google Drive, find the newly created `data_...` folder, and download those `.tif` files to your computer.

---

## 💻 Step 2: Running the App

Now that you have your satellite data, you can run the app! Because we are dealing with tricky mapping data, **you absolutely have to use Anaconda.** Please do yourself a favor and don't try to use standard `pip install` on your normal Python setup.

**Why Conda?**
This project relies heavily on a tool called `rasterio`. Installing it with standard `pip` is a huge headache because it requires complicated background files to work right. Anaconda is magic here: when you tell it to install `rasterio`, it automatically figures out and pulls exactly the right versions of everything you need, saving you from nasty errors.

### How to Install & Run:

1. **Make a new Conda environment:**
   ```bash
   conda create -n ecoscepter python=3.10
   ```
2. **Turn it on:**
   ```bash
   conda activate ecoscepter
   ```
3. **Install the heavy mapping tool (Conda handles the rest!):**
   ```bash
   conda install -c conda-forge rasterio
   ```
4. **Install the rest of the project:**
   *(Now that the hard stuff is done, you can use pip for the rest)*
   ```bash
   pip install -r requirements.txt
   ```
5. **Start the app:**
   ```bash
   streamlit run app.py
   ```
Once the app opens in your browser, just drag and drop the `.tif` files you downloaded from Google Drive into the sidebar!

---

## 🔮 What's Next? (And The Wall I Hit)

This project does a great job at checking plant health. But I've hit a wall when trying to make it bigger. Because it was vibe-coded without a strong plan, adding new, complicated features right now feels like building a house on a shaky foundation.

If someone wanted to clean this up and add more to it, here is what I'd love to see:

* **Finding Towns:** Changing the code so it can spot and track human settlements, not just plants.
* **Checking Land Types:** Figuring out exactly what kind of land we are looking at (like if it's currently a marsh, swamp, dry land, flooded, or empty).
* **Cleaning Up the Code:** Making the `scripts/` folder much stronger so it can handle huge amounts of data without crashing, making it easier for others to help.

---

## 📂 What's Inside?

Here is a quick look at how the files are set up:

* `app.py`: The main file to start the app.
* `export.js` / `docs.md`: The Google Earth Engine code and logic to download satellite data.
* `scripts/`: Where the real local work happens (doing the math for health, handling clouds, and finding changes).
* `demo.ipynb`: A practice notebook to see how the math actually works.

Thanks for checking out EcoScepter! Feel free to look around, run the app, and play with the data.
