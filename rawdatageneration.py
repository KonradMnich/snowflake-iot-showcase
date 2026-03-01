from datetime import datetime
import os
import pathlib
import shutil
import numpy
import pandas
from dotenv import load_dotenv
import snowflake.connector


if __name__ == '__main__':
    # Generate data
    print('Generating data')
    duration_s = pandas.Timedelta(minutes=5).total_seconds()
    frequency_hz = 50
    periods = int(duration_s * frequency_hz)
    sensorsIds = [1, 2]
    data = []
    now = datetime.now()
    for sensor in sensorsIds:
        sData = pandas.DataFrame({
            'timestamp': pandas.date_range(
                start=now,
                freq=pandas.Timedelta(seconds=1 / frequency_hz),
                periods=periods,
            ).astype('int64') // int(1e6),
            'value1': numpy.random.random(periods),
            'sensor': sensor,
        })
        data.append(sData)
    dataDf = pandas.concat(data, ignore_index=True)
    load_dotenv()
    dataPath = os.getenv('ONPREM_DATA_PATH')
    shutil.rmtree(dataPath)
    os.makedirs(dataPath)
    targetPath = os.path.join(dataPath, f'{int(now.timestamp())}.ndjson') 
    dataDf.to_json(targetPath, orient='records', lines=True)
        
    # Upload data to stage and trigger snowpipe
    ctx = snowflake.connector.connect(
        user='SVC_SNOWPIPE',
        password=os.getenv('SVC_SNOWPIPE_PASSWORD'),
        account=os.getenv('ACCOUNT_ID')
    )
    cursor = ctx.cursor()
    try:
        print('Uploading data')
        cursor.execute('USE DATABASE IOT_DB;')
        cursor.execute('USE SCHEMA BRONZE;')
        cursor.execute(
            f'PUT file://{pathlib.Path(targetPath).as_posix()} @iot_stage',
        )
        
        print('Triggerring pipe')
        cursor.execute('ALTER PIPE IOT_DB.BRONZE.iot_pipe REFRESH;')
    except Exception as e:
        print(f'Problem while interacting with snowflake:\n{e}') 
    finally:
        cursor.close()
        ctx.close()
    print('Script completed')
