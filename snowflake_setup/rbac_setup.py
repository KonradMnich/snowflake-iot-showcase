import os
from dotenv import load_dotenv
import snowflake.connector


# Create snowflake context
load_dotenv()
ctx = snowflake.connector.connect(
    user=os.getenv('ACCOUNTADMIN_USER'),
    password=os.getenv('ACCOUNTADMIN_PASSWORD'),
    account=os.getenv('ACCOUNT_ID')
)

# Create roles
print('Creating roles')
cursor = ctx.cursor()
try:
    cursor.execute("USE ROLE USERADMIN")
    ctx.execute_string(
        """
        CREATE ROLE IF NOT EXISTS LOADER_FR;      -- Data ingestion
        CREATE ROLE IF NOT EXISTS TRANSFORMER_FR; -- Dbt transformations
        CREATE ROLE IF NOT EXISTS ANALYST_FR;     -- Clean data reads
        """
    )

    # Create users
    # Note: service users are configured as "type=person" for simplicity, but best practice
    #  suggests they should be type=service and accessed via key-pair authentication with a network policy
    print('Creating users')
    cursor.execute(
        "CREATE USER IF NOT EXISTS SVC_SNOWPIPE PASSWORD = %s DEFAULT_ROLE = LOADER_FR",
        params=(os.getenv('SVC_SNOWPIPE_PASSWORD'),)
    )
    cursor.execute(
        "CREATE USER IF NOT EXISTS SVC_TRANSFORMER PASSWORD = %s DEFAULT_ROLE = TRANSFORMER_FR",
        params=(os.getenv('SVC_TRANSFORMER_PASSWORD'),)
    )
    cursor.execute(
        "CREATE USER IF NOT EXISTS SVC_GRAFANA PASSWORD = %s DEFAULT_ROLE = ANALYST_FR",
        params=(os.getenv('SVC_GRAFANA_PASSWORD'),)
    )
    cursor.execute(
        "CREATE USER IF NOT EXISTS JOHN_SMITH PASSWORD = %s DEFAULT_ROLE = ANALYST_FR",
        params=(os.getenv('JOHN_SMITH_PASSWORD'),)
    )

    # Create DBs and schemas
    print('Creating database and schema')
    ctx.execute_string(
        """
        USE ROLE SYSADMIN;
        CREATE DATABASE IF NOT EXISTS IOT_DB;
        USE DATABASE IOT_DB;
        CREATE SCHEMA IF NOT EXISTS BRONZE;
        CREATE SCHEMA IF NOT EXISTS SILVER;
        CREATE SCHEMA IF NOT EXISTS GOLD;
        """
    )

    # Create a raw landing table
    print('Creating landing table')
    cursor.execute(
        """
        CREATE OR REPLACE TABLE IOT_DB.BRONZE.RAW_IOT_DATA (
            raw_payload VARIANT,
            ingested_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
        )
        CHANGE_TRACKING = TRUE;
        """
    )

    # Create table for structured data
    print('Creating table for structured data')
    cursor.execute(
        """
        CREATE OR REPLACE TABLE IOT_DB.SILVER.MEASUREMENTS (
            sensor INT,
            timestamp TIMESTAMP_TZ,
            value1 FLOAT,
            bronze_load_ts TIMESTAMP_NTZ,
            silver_load_ts TIMESTAMP_NTZ
        );
        """
    )

    # Create warehouse
    print('Creating warehouse')
    cursor.execute(
        """
        CREATE WAREHOUSE IF NOT EXISTS IOT_WH WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60;
        """
    )


    # Assign roles
    print('Assigning priviledges to roles')
    ctx.execute_string(
        """
        USE ROLE SECURITYADMIN;

        -- Loader
        GRANT USAGE ON DATABASE IOT_DB TO ROLE LOADER_FR;
        GRANT USAGE ON SCHEMA IOT_DB.BRONZE TO ROLE LOADER_FR;
        GRANT INSERT, SELECT ON TABLE IOT_DB.BRONZE.RAW_IOT_DATA TO ROLE LOADER_FR;
        GRANT CREATE PIPE ON SCHEMA IOT_DB.BRONZE TO ROLE LOADER_FR;
        GRANT CREATE STAGE ON SCHEMA IOT_DB.BRONZE TO ROLE LOADER_FR;

        -- Transformer
        GRANT USAGE ON DATABASE IOT_DB TO ROLE TRANSFORMER_FR;
        GRANT USAGE ON SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT USAGE ON SCHEMA IOT_DB.SILVER TO ROLE TRANSFORMER_FR;
        GRANT SELECT ON ALL TABLES IN SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT SELECT ON FUTURE TABLES IN SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT CREATE STREAM ON SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT SELECT ON ALL STREAMS IN SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT SELECT ON FUTURE STREAMS IN SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT CREATE TASK ON SCHEMA IOT_DB.BRONZE TO ROLE TRANSFORMER_FR;
        GRANT EXECUTE TASK ON ACCOUNT TO ROLE TRANSFORMER_FR;
        GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA IOT_DB.SILVER TO ROLE TRANSFORMER_FR;
        GRANT SELECT, INSERT, UPDATE ON FUTURE TABLES IN SCHEMA IOT_DB.SILVER TO ROLE TRANSFORMER_FR;

        -- Analyst
        GRANT USAGE ON DATABASE IOT_DB TO ROLE ANALYST_FR;
        GRANT USAGE ON SCHEMA IOT_DB.GOLD TO ROLE ANALYST_FR;
        GRANT SELECT ON ALL VIEWS IN SCHEMA IOT_DB.GOLD TO ROLE ANALYST_FR;
        GRANT SELECT ON FUTURE VIEWS IN SCHEMA IOT_DB.GOLD TO ROLE ANALYST_FR;

        -- Assigning warehouses
        GRANT USAGE ON WAREHOUSE IOT_WH TO ROLE LOADER_FR;
        GRANT USAGE ON WAREHOUSE IOT_WH TO ROLE TRANSFORMER_FR;
        GRANT USAGE ON WAREHOUSE IOT_WH TO ROLE ANALYST_FR;

        -- Grant roles to users
        GRANT ROLE LOADER_FR TO USER SVC_SNOWPIPE;
        GRANT ROLE TRANSFORMER_FR TO USER SVC_TRANSFORMER;
        GRANT ROLE ANALYST_FR TO USER SVC_GRAFANA;
        GRANT ROLE ANALYST_FR TO USER JOHN_SMITH;
        """
    )
except Exception as e:
    print(f'Exception in the script:\n{e}')
finally:
    cursor.close()
    ctx.close()
print('Script completed')
