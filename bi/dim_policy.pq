let
    Source = Csv.Document(File.Contents(DataFolder & "\dim_policy.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"policy", type text}}, "en-US")
in
    Typed
