import azure.functions as func
import azure.durable_functions as df

from datetime import date
from src.ingestion.main import run_ingestion
from src.ingestion.registry import get_force_registry


app = df.DFApp(http_auth_level=func.AuthLevel.FUNCTION)


@app.route(route="ingest-crime", methods=["POST"])

@app.durable_client_input(client_name="client")



async def ingest_crime(req: func.HttpRequest, client: df.DurableOrchestrationClient) -> func.HttpResponse:

    try:

        body = req.get_json()

        reporting_date = date(
            int(body["year"]),
            int(body["month"]),
            1
        )

    except (ValueError, TypeError, KeyError):
        return func.HttpResponse(
            "A valid year and month are required.",
            status_code=400
        )
    
    input_data = {
        "year": reporting_date.strftime("%Y"),
        "month": reporting_date.strftime("%m"),
        "forces": [
            force["force_id"]
            for force in get_force_registry()
        ]
    }

    instance_id = await client.start_new(
        "crime_ingestion_orchestrator",
        client_input=input_data
    )

    return client.create_check_status_response(
        req, instance_id
    )
        


@app.orchestration_trigger(context_name="context")

def crime_ingestion_orchestrator(context: df.DurableOrchestrationContext):

    input_data = context.get_input()
    
    year = input_data["year"]
    
    month = input_data["month"]
    
    forces = input_data["forces"]

    completed_forces = []
    failed_forces = []
    records_ingested = 0
    skipped_neighbourhoods = 0


    for index, force_id in enumerate(forces, start=1):

        context.set_custom_status({
            "current_force": force_id,
            "progress": f"{index}/{len(forces)}",
            "completed_forces": len(completed_forces),
            "failed_forces": len(failed_forces)
        })

        try:

            result = yield context.call_activity(
                "crime_ingestion_activity",
                {
                    "force_id": force_id,
                    "year": year,
                    "month": month
                }
            )

            completed_forces.append(force_id)

            records_ingested += result["records_ingested"]
            skipped_neighbourhoods += result["skipped_neighbourhoods"]

        except Exception as error:

            failed_forces.append({
                "force_id": force_id,
                "reason": str(error)
            })

    summary = {
        "status": "failed" if failed_forces else "success",
        "reporting_month": f"{year}-{month}",
        "total_forces": len(forces),
        "completed_forces": len(completed_forces),
        "failed_forces": failed_forces,
        "records_ingested": records_ingested,
        "skipped_neighbourhoods": skipped_neighbourhoods
    }

    context.set_custom_status(summary)

    if failed_forces:
        raise RuntimeError(
            f"Ingestion failed for {len(failed_forces)} police forces"
        )

    return summary

@app.activity_trigger(input_name="input_data")
def crime_ingestion_activity(input_data: dict):

    result = run_ingestion(
        input_data["force_id"],
        input_data["year"],
        input_data["month"]
    )

    if result["status"] != "success":
        raise RuntimeError(
            f"Extraction failed for {input_data['force_id']}: "
            f"{result.get('failed_neighbourhoods', [])}"
        )

    return result
