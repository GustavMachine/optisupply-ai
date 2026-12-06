let
    Source = Csv.Document(File.Contents(DataFolder & "\sensitivity.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"budget_factor", type number}, {"policy", type text}, {"total_cost", type number}, {"fill_rate", type number}, {"lost_units", Int64.Type}, {"average_inventory", type number}, {"budget_used", type number}}, "en-US")
in
    Typed
