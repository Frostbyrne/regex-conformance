// Harness for Go's regexp (stdlib, RE2 syntax). JSON lines in/out per ../../../PROTOCOL.md.
// Byte offsets are converted to code point offsets. Flags i/m/s are applied as a leading (?ims) group;
// fullmatch compiles the pattern as given (to report its own errors), then as \A(?:PATTERN)\z.
// Lone surrogate escapes in the JSON (which encoding/json would silently turn into U+FFFD) are detected and the
// affected case reported as unsupported.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"runtime"
	"strings"
	"unicode"
)

const lone = '\U0010FFFE'

// lineHadLone is set by markLoneSurrogates when the current request line really contained a lone-surrogate
// escape, so a genuine U+10FFFE (a noncharacter the corpus samples) is not mistaken for the sentinel.
var lineHadLone bool

type Case struct {
	Re    string   `json:"re"`
	Flags []string `json:"flags"`
	S     string   `json:"s"`
	Mode  string   `json:"mode"`
}

type Req struct {
	Op    string `json:"op"`
	Cases []Case `json:"cases"`
}

var flagsSupported = []string{"i", "m", "s", "u"}

func cpTable(s string) []int {
	t := make([]int, len(s)+1)
	n := 0
	for b := range s { // ranges over rune starts
		t[b] = n
		n++
	}
	t[len(s)] = n
	return t
}

func runCase(c Case) (res interface{}) {
	defer func() {
		if r := recover(); r != nil {
			res = fmt.Sprintf("err:runtime:panic:%v", r)
		}
	}()
	pre := ""
	for _, f := range c.Flags {
		switch f {
		case "i", "m", "s":
			pre += f
		case "u":
		default:
			return "err:unsupported flag " + f
		}
	}
	if lineHadLone && (strings.ContainsRune(c.Re, lone) || strings.ContainsRune(c.S, lone)) {
		return "err:runtime:lone surrogate not representable in UTF-8 (harness limitation)"
	}
	pat := c.Re
	if pre != "" {
		pat = "(?" + pre + ")" + pat
	}
	re, err := regexp.Compile(pat)
	if err != nil {
		return "err:compile:" + err.Error()
	}
	all := false
	switch c.Mode {
	case "", "search":
	case "findall":
		all = true
	case "fullmatch":
		w := `\A(?:` + c.Re + `)\z`
		if pre != "" {
			w = "(?" + pre + ")" + w
		}
		re, err = regexp.Compile(w)
		if err != nil {
			return "err:compile:fullmatch-wrap:" + err.Error()
		}
	default:
		return "err:runtime:unknown mode " + c.Mode
	}
	var locs [][]int
	if all {
		locs = re.FindAllStringSubmatchIndex(c.S, -1)
	} else if l := re.FindStringSubmatchIndex(c.S); l != nil {
		locs = [][]int{l}
	}
	t := cpTable(c.S)
	m := make([][]int, 0, len(locs))
	groups := make([]interface{}, 0)
	for k, l := range locs {
		m = append(m, []int{t[l[0]], t[l[1]]})
		if k == 0 {
			for g := 2; g+1 < len(l); g += 2 {
				if l[g] < 0 {
					groups = append(groups, nil)
				} else {
					groups = append(groups, []int{t[l[g]], t[l[g+1]]})
				}
			}
		}
	}
	return map[string]interface{}{"m": m, "groups": groups}
}

// markLoneSurrogates replaces JSON escapes of unpaired surrogates by the escape of U+10FFFE.
func markLoneSurrogates(line string) string {
	lineHadLone = false
	if !strings.Contains(line, `\u`) {
		return line
	}
	hex := func(i int) int {
		if i+6 <= len(line) && line[i] == '\\' && line[i+1] == 'u' {
			v := 0
			for _, ch := range line[i+2 : i+6] {
				d := strings.IndexRune("0123456789abcdef", unicode.ToLower(ch))
				if d < 0 {
					return -1
				}
				v = v*16 + d
			}
			return v
		}
		return -1
	}
	var sb strings.Builder
	last, changed := 0, false
	for i := 0; i < len(line); {
		if line[i] != '\\' {
			i++
			continue
		}
		v := hex(i)
		if v < 0 {
			i += 2
			continue
		}
		isLone := false
		if v >= 0xD800 && v < 0xDC00 {
			w := hex(i + 6)
			isLone = !(w >= 0xDC00 && w < 0xE000)
		} else if v >= 0xDC00 && v < 0xE000 {
			isLone = true
		}
		if isLone {
			sb.WriteString(line[last:i])
			sb.WriteString(`􏿾`)
			changed = true
			i += 6
			last = i
			continue
		}
		if v >= 0xD800 && v < 0xDC00 {
			i += 12
		} else {
			i += 6
		}
	}
	if !changed {
		return line
	}
	lineHadLone = true
	sb.WriteString(line[last:])
	return sb.String()
}

func main() {
	runtime.GOMAXPROCS(1)
	if len(os.Args) > 1 && os.Args[1] != "go" {
		fmt.Fprintln(os.Stderr, "usage: rx_go [go]")
		os.Exit(2)
	}
	in := bufio.NewReaderSize(os.Stdin, 1<<20)
	out := bufio.NewWriter(os.Stdout)
	enc := json.NewEncoder(out)
	enc.SetEscapeHTML(false)
	for {
		line, err := in.ReadString('\n')
		line = strings.TrimSpace(line)
		if line != "" {
			var req Req
			var resp interface{}
			if e := json.Unmarshal([]byte(markLoneSurrogates(line)), &req); e != nil {
				resp = map[string]string{"error": "bad json: " + e.Error()}
			} else if req.Op == "info" {
				resp = map[string]interface{}{
					"impl":  fmt.Sprintf("go-regexp %s (Unicode %s)", runtime.Version(), unicode.Version),
					"flags": flagsSupported,
				}
			} else if req.Op == "match" {
				r := make([]interface{}, len(req.Cases))
				for i, c := range req.Cases {
					r[i] = runCase(c)
				}
				resp = map[string]interface{}{"r": r}
			} else {
				resp = map[string]string{"error": "unknown op"}
			}
			enc.Encode(resp)
			out.Flush()
		}
		if err != nil {
			return
		}
	}
}
