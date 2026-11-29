package ortain

import (
 "bytes"
 "encoding/json"
 "fmt"
 "io"
 "net/http"
 "net/url"
 "time"
)
type Client struct { URL string; Token string }
func (c Client) Request(route string, body any) ([]byte, error) {
 var data io.Reader
 method := "GET"
 if body != nil { b,err:=json.Marshal(body); if err!=nil{return nil,err}; data=bytes.NewReader(b); method="POST" }
 base:=c.URL; if base=="" {base="http://127.0.0.1:4318"}
 req,err:=http.NewRequest(method,base+"/api/"+route,data); if err!=nil{return nil,err}
 req.Header.Set("Authorization","Bearer "+c.Token); req.Header.Set("Content-Type","application/json")
 response,err:=(&http.Client{Timeout:10*time.Second}).Do(req); if err!=nil{return nil,err}; defer response.Body.Close()
 raw,err:=io.ReadAll(response.Body); if err!=nil{return nil,err}; if response.StatusCode!=200{return nil,fmt.Errorf("ORTAIN: %s",raw)}; return raw,nil
}
func(c Client) Files()([]byte,error){return c.Request("files",nil)}
func(c Client) Read(path string)([]byte,error){return c.Request("file?path="+url.QueryEscape(path),nil)}
func(c Client) Write(path,text string,sha256 any)([]byte,error){return c.Request("file",map[string]any{"path":path,"text":text,"sha256":sha256})}
func(c Client) ClearCache()([]byte,error){return c.Request("cache/clear",map[string]any{})}
