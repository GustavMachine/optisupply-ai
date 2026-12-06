let
    Source = Csv.Document(File.Contents(DataFolder & "\ledger.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"scenario", type text}, {"policy", type text}, {"day", Int64.Type}, {"id", type text}, {"demand", Int64.Type}, {"order", Int64.Type}, {"arrival", Int64.Type}, {"inventory", Int64.Type}, {"lost_sales", Int64.Type}, {"purchase", type number}, {"ordering", type number}, {"holding", type number}, {"shortage", type number}, {"data_status", type text}, {"economics_status", type text}}, "en-US")
in
    Typed
