# Loja Project

This project simulates an e-commerce store environment, including data generation, database setup (local and cloud), and data simulation scripts. It serves as a practical exercise for learning concepts related to data engineering and cloud infrastructure for the Google Cloud certification.

## Project Structure

- `data_lake/`: Contains raw data like clickstreams and reviews.
- `data_seeds/`: CSV files for initial database seeding (customers, products, inventory).
- `database/`: SQL scripts for database initialization and the local SQLite database file.
- `scripts/`: Python scripts for various tasks:
    - `gerador_reviews.py`: Generates fake product reviews.
    - `seed_data.py`: Seeds the database with initial data.
    - `setup_cloud_db.py`: Script to set up a cloud database.
    - `setup_cloud_infra.sh`: Shell script for setting up cloud infrastructure.
    - `setup_local_db.py`: Script to set up the local SQLite database.
    - `unified_simulator.py`: A unified simulator for generating various types of data.
- `config_cloud.env`: Environment variables for cloud configuration (should be in `.gitignore`).
- `requirements.txt`: Python package dependencies.

## How to Run

1.  **Set up the local database:**
    ```bash
    python scripts/setup_local_db.py
    ```

2.  **Seed the database:**
    ```bash
    python scripts/seed_data.py
    ```

3.  **Run the simulator:**
    ```bash
    python scripts/unified_simulator.py
    ```

## Goal

The primary goal of this project is to learn and apply data engineering concepts required for Google Cloud certification. It covers data generation, storage in a data lake, database management, and automation of infrastructure setup.
