# English territorial police forces grouped by region.

ENGLAND_POLICE_FORCES = {
    "London": [
        "metropolitan",
        "city-of-london",
    ],
    "South East": [
        "hampshire",
        "kent",
        "surrey",
        "sussex",
        "thames-valley",
    ],
    "South West": [
        "avon-and-somerset",
        "devon-and-cornwall",
        "dorset",
        "gloucestershire",
        "wiltshire",
    ],
    "East of England": [
        "bedfordshire",
        "cambridgeshire",
        "essex",
        "hertfordshire",
        "norfolk",
        "suffolk",
    ],
    "East Midlands": [
        "derbyshire",
        "leicestershire",
        "lincolnshire",
        "northamptonshire",
        "nottinghamshire",
    ],
    "West Midlands": [
        "staffordshire",
        "warwickshire",
        "west-mercia",
        "west-midlands",
    ],
    "North West": [
        "cheshire",
        "cumbria",
        "greater-manchester",
        "lancashire",
        "merseyside",
    ],
    "North East": [
        "cleveland",
        "durham",
        "northumbria",
    ],
    "Yorkshire and the Humber": [
        "humberside",
        "north-yorkshire",
        "south-yorkshire",
        "west-yorkshire",
    ],
}


def get_force_registry():
    """
    Return the configured English police forces
    and their assigned reporting regions.
    """
    return [
        {
            "force_id": force_id,
            "region": region,
            "country": "England",
        }
        for region, forces in ENGLAND_POLICE_FORCES.items()
        for force_id in forces
    ]
