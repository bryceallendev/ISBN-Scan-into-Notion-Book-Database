def handler(pd: "pipedream"):
    msrp_string = pd.steps["ISBNDB_Call"]["$return_value"]["book"]["msrp"]
    msrp_number = float(msrp_string) if msrp_string else 0.00

    return {"foo": {"msrp": msrp_number}}