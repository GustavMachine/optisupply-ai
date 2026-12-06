let
    Source = Csv.Document(File.Contents(DataFolder & "\dim_day.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"day", Int64.Type}}, "en-US")
in
    Typed
