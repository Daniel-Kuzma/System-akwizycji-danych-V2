from aiomqtt import Client
from core.settings import settings
from telemetry.service import save_telemeter_in_database
from database.core import LocalAsyncSession
from telemetry.schemas import TelemetryPayload
import asyncio
import ast



async def main():
    async with Client(settings.mqtt_broker) as client:
        await client.subscribe("Temperature")
        async for message in client.messages:
            try:
                data = message.payload 
                decode_data = data.decode("utf-8")
                data_dict = ast.literal_eval(decode_data)
                payload = TelemetryPayload.model_validate(data_dict)
            except Exception as e:
                print("Payload is not valid")
                continue
            
            async with LocalAsyncSession() as db:
                data_save = await save_telemeter_in_database(payload.token,
                                                    payload.odczyt_temperatury,
                                                    payload.odczyt_wilgotnosc,
                                                    db 
                                                    )
            if not data_save:
                print("Token cant be verify")
            else: 
                print(data_save)
                 
if __name__ == "__main__":
   with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(main())
