# 🌱 EcoScepter

*A fun, AI-assisted project for checking plant health over time.*

Hey there! Welcome to **EcoScepter**.

Before you look at the code, I want to be super honest with you about how this was made. This whole project was totally **vibe-coded**. I didn't make a big plan or write strict tests. Instead, I just worked with AI to quickly test one main idea:

> **Can we accurately check plant health over time using satellite pictures?**

The answer is yes, and this project proves it! But because it was thrown together so fast, the code is a bit messy. It does exactly what it was meant to do, but it's definitely not ready for professional use.

---

## ⚠️ Read This Before Running

Because we are dealing with tricky mapping data, **you absolutely have to use Anaconda.** Please do yourself a favor and don't try to use standard `pip install` on your normal Python setup.

**Why Conda?**
This project relies heavily on `rasterio`. Installing it with standard `pip` is a huge headache because it requires complicated background files (C/C++ GDAL libraries) to work right, and it is incredibly picky about `numpy` versions. Anaconda is magic here: when you tell it to install `rasterio`, it automatically figures out and pulls exactly the right versions of `gdal` and `numpy` for you, saving you from version mismatch nightmares.

### How to Install:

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
* `scripts/`: Where the real work happens (like doing the math for health, handling clouds, and finding changes).
* `demo.ipynb`: A practice notebook to see how the math actually works.

Thanks for checking out EcoScepter! Feel free to look around, run the app, and play with the data.