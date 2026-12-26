package gotmpl

import (
	"bytes"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"
	"text/template"

	"gopkg.in/yaml.v3"
)

type provisioningFile struct {
	Templates []struct {
		Name     string `yaml:"name"`
		Template string `yaml:"template"`
	} `yaml:"templates"`
}

type alert struct {
	Labels       map[string]string
	Annotations  map[string]string
	Values       map[string]any
	DashboardURL string
	GeneratorURL string
}

type alertList struct {
	Firing   []alert
	Resolved []alert
}

type notification struct {
	Alerts       alertList
	CommonLabels map[string]string
}

func loadTemplates(t *testing.T) *template.Template {
	t.Helper()

	path := filepath.Join("..", "..", "critical-slack-contact-point.yml")
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatalf("read contact point provisioning: %v", err)
	}

	var provisioning provisioningFile
	if err := yaml.Unmarshal(data, &provisioning); err != nil {
		t.Fatalf("parse contact point YAML: %v", err)
	}
	if len(provisioning.Templates) != 1 {
		t.Fatalf("got %d templates, want 1", len(provisioning.Templates))
	}
	if provisioning.Templates[0].Name != "homelab" {
		t.Fatalf("got template set %q, want homelab", provisioning.Templates[0].Name)
	}

	funcs := template.FuncMap{
		"match": func(pattern, value string) (bool, error) {
			return regexp.MatchString(pattern, value)
		},
		"reReplaceAll": func(pattern, replacement, value string) string {
			return regexp.MustCompile(pattern).ReplaceAllString(value, replacement)
		},
		"stringSlice": func(values ...string) []string {
			return values
		},
		"toLower": strings.ToLower,
		"toUpper": strings.ToUpper,
	}

	parsed, err := template.New("homelab").Funcs(funcs).Parse(provisioning.Templates[0].Template)
	if err != nil {
		t.Fatalf("parse Grafana template text: %v", err)
	}
	return parsed
}

func render(t *testing.T, templates *template.Template, name string, data any) string {
	t.Helper()
	var output bytes.Buffer
	if err := templates.ExecuteTemplate(&output, name, data); err != nil {
		t.Fatalf("render %s: %v", name, err)
	}
	return output.String()
}

func TestNumberFormatting(t *testing.T) {
	templates := loadTemplates(t)
	cases := []struct {
		value float64
		want  string
	}{
		{1.04, "1.0"},
		{29.4, "29"},
		{123, "123"},
		{999.4, "999"},
		{6712, "6.7k"},
		{67120, "67k"},
		{89000, "89k"},
		{101000, "100k"},
		{1234000, "1.2m"},
		{12000000, "12m"},
		{1.2e12, "1.2t"},
		{4.5e13, "45t"},
	}

	for _, test := range cases {
		got := render(t, templates, "homelab.num", test.value)
		t.Logf("homelab.num(%g) = %q", test.value, got)
		if got != test.want {
			t.Errorf("homelab.num(%g) = %q, want %q", test.value, got, test.want)
		}
	}
}

func TestHostFormatting(t *testing.T) {
	templates := loadTemplates(t)
	cases := []struct {
		name   string
		labels map[string]string
		want   string
	}{
		{
			name: "domain instance and Proxmox node",
			labels: map[string]string{
				"instance": "guest-1.example.test:9100",
				"pve_node": "pve-a",
			},
			want: "guest-1 (pve-a)",
		},
		{
			name: "IPv4 instance with port",
			labels: map[string]string{
				"instance": "192.0.2.5:9100",
			},
			want: "192.0.2.5",
		},
		{
			name: "guest label",
			labels: map[string]string{
				"guest": "guest-1",
			},
			want: "guest-1",
		},
	}

	for _, test := range cases {
		got := render(t, templates, "homelab.host", alert{Labels: test.labels})
		t.Logf("homelab.host(%s) = %q", test.name, got)
		if got != test.want {
			t.Errorf("homelab.host(%s) = %q, want %q", test.name, got, test.want)
		}
	}
}

func TestSlackTitleAndTextUseCompactGroupedAlerts(t *testing.T) {
	templates := loadTemplates(t)
	singleFiring := alert{
		Labels: map[string]string{"guest": "guest-1"},
		Annotations: map[string]string{
			"summary":    "Disk pressure",
			"runbook_url": "https://example.test/runbook",
		},
		Values: map[string]any{"A": 123.4},
	}

	threeFiring := []alert{
		{
			Labels:       map[string]string{"guest": "guest-1", "pve_node": "pve-a"},
			DashboardURL: "https://example.test/dashboard",
		},
		{Labels: map[string]string{"guest": "guest-2"}},
		{Labels: map[string]string{"guest": "guest-3"}},
	}

	twentyFiveFiring := make([]alert, 25)
	twentyFiveResolved := make([]alert, 25)
	wantTwentyFiveLines := make([]string, 25)
	for i := range twentyFiveFiring {
		guest := fmt.Sprintf("guest-%02d", i+1)
		twentyFiveFiring[i] = alert{Labels: map[string]string{"guest": guest}}
		twentyFiveResolved[i] = alert{Labels: map[string]string{"guest": guest}}
		wantTwentyFiveLines[i] = guest
	}

	cases := []struct {
		name      string
		message   notification
		wantTitle string
		wantText    string
		wantMessage string
	}{
		{
			name: "one firing alert keeps the detailed line",
			message: notification{
				Alerts:       alertList{Firing: []alert{singleFiring}},
				CommonLabels: map[string]string{"alertname": "Disk pressure"},
			},
			wantTitle: "🔴 Disk pressure · 1",
			wantText:  "• guest-1 — Disk pressure (123)\n<https://example.test/runbook|Open>",
		},
		{
			name: "three firing alerts use one line per alert and one group link",
			message: notification{
				Alerts:       alertList{Firing: threeFiring},
				CommonLabels: map[string]string{"alertname": "CPU pressure"},
			},
			wantTitle: "🔴 CPU pressure · 3",
			wantText:    "guest-1 (pve-a)\nguest-2\nguest-3\n<https://example.test/dashboard|Open>",
			wantMessage: "🔴 CPU pressure · 3\nguest-1 (pve-a)\nguest-2\nguest-3\n<https://example.test/dashboard|Open>",
		},
		{
			name: "same host alerts show their differing mount points",
			message: notification{
				Alerts: alertList{Firing: []alert{
					{
						Labels:       map[string]string{"guest": "guest-1", "mountpoint": "/"},
						Annotations:  map[string]string{"short": "/"},
						DashboardURL: "https://example.test/dashboard",
					},
					{
						Labels:      map[string]string{"guest": "guest-1", "mountpoint": "/var"},
						Annotations: map[string]string{"short": "/var"},
					},
				}},
				CommonLabels: map[string]string{"alertname": "Disk pressure"},
			},
			wantTitle:   "🔴 Disk pressure · 2",
			wantText:    "guest-1 · mountpoint=/\nguest-1 · mountpoint=/var\n<https://example.test/dashboard|Open>",
			wantMessage: "🔴 Disk pressure · 2\nguest-1 · mountpoint=/\nguest-1 · mountpoint=/var\n<https://example.test/dashboard|Open>",
		},
		{
			name: "twenty five firing alerts show one line per alert",
			message: notification{
				Alerts:       alertList{Firing: twentyFiveFiring},
				CommonLabels: map[string]string{"alertname": "Disk pressure"},
			},
			wantTitle: "🔴 Disk pressure · 25",
			wantText:  strings.Join(wantTwentyFiveLines, "\n"),
		},
		{
			name: "twenty five resolved alerts show one line per alert",
			message: notification{
				Alerts:       alertList{Resolved: twentyFiveResolved},
				CommonLabels: map[string]string{"alertname": "Disk pressure"},
			},
			wantTitle: "🟢 Disk pressure · 25 recovered",
			wantText:  strings.Join(wantTwentyFiveLines, "\n"),
		},
		{
			name: "firing and resolved alerts use one line per alert and one firing link",
			message: notification{
				Alerts: alertList{
					Firing: []alert{
						{
							Labels: map[string]string{"guest": "guest-1"},
							Annotations: map[string]string{
								"runbook_url": "https://example.test/firing-runbook",
								"short":      "CPU high",
							},
							DashboardURL:  "https://example.test/firing-dashboard",
							GeneratorURL: "https://example.test/firing-generator",
						},
						{Labels: map[string]string{"guest": "guest-2"}},
					},
					Resolved: []alert{
						{Labels: map[string]string{"guest": "node-a", "pve_node": "pve-a"}},
						{Labels: map[string]string{"guest": "guest-3"}},
					},
				},
				CommonLabels: map[string]string{"alertname": "CPU pressure"},
			},
			wantTitle: "🔴 CPU pressure · 2",
			wantText:  "guest-1 · CPU high\nguest-2\n🟢 recovered:\nnode-a (pve-a)\nguest-3\n<https://example.test/firing-runbook|Open>",
		},
		{
			name: "resolved alerts use one line per alert and the first resolved link",
			message: notification{
				Alerts: alertList{Resolved: []alert{
					{
						Labels:       map[string]string{"guest": "guest-1"},
						DashboardURL: "https://example.test/resolved-dashboard",
					},
					{
						Labels:      map[string]string{"guest": "guest-2"},
						Annotations: map[string]string{"runbook_url": "https://example.test/second-runbook"},
					},
				}},
				CommonLabels: map[string]string{"alertname": "Memory pressure"},
			},
			wantTitle: "🟢 Memory pressure · 2 recovered",
			wantText:  "guest-1\nguest-2\n<https://example.test/resolved-dashboard|Open>",
		},
		{
			name: "one resolved alert shows its host without the fault text",
			message: notification{
				Alerts: alertList{Resolved: []alert{{
					Labels:       map[string]string{"guest": "guest-1"},
					Annotations:  map[string]string{"summary": "The queue is full."},
					GeneratorURL: "https://example.test/recovered-generator",
				}}},
				CommonLabels: map[string]string{"alertname": "Queue pressure"},
			},
			wantTitle: "🟢 Queue pressure · 1 recovered",
			wantText:  "guest-1\n<https://example.test/recovered-generator|Open>",
		},
		{
			name: "one failed check shows its rule name without the error text",
			message: notification{
				Alerts: alertList{Firing: []alert{{
					Labels:       map[string]string{"rulename": "Backup age", "ref_id": "A"},
					Annotations:  map[string]string{"summary": "query failed"},
					GeneratorURL: "https://example.test/check",
				}}},
				CommonLabels: map[string]string{"alertname": "DatasourceError"},
			},
			wantTitle: "🔴 Check failed · 1",
			wantText:  "• Backup age\n<https://example.test/check|Open>",
		},
		{
			name: "recovered checks without data show their rule names only",
			message: notification{
				Alerts: alertList{Resolved: []alert{
					{Labels: map[string]string{"rulename": "Backup age", "ref_id": "A"}, GeneratorURL: "https://example.test/check"},
					{Labels: map[string]string{"rulename": "Queue length", "ref_id": "B"}},
				}},
				CommonLabels: map[string]string{"alertname": "DatasourceNoData"},
			},
			wantTitle: "🟢 Check without data · 2 recovered",
			wantText:  "Backup age\nQueue length\n<https://example.test/check|Open>",
		},
		{
			name: "one firing alert without a host keeps its text beside a recovered one",
			message: notification{
				Alerts: alertList{
					Firing: []alert{{
						Annotations:  map[string]string{"summary": "No backup today."},
						GeneratorURL: "https://example.test/backup",
					}},
					Resolved: []alert{{Labels: map[string]string{"guest": "guest-1"}}},
				},
				CommonLabels: map[string]string{"alertname": "Backup"},
			},
			wantTitle: "🔴 Backup · 1",
			wantText:  "No backup today.\n🟢 recovered:\nguest-1\n<https://example.test/backup|Open>",
		},
		{
			name: "short annotations appear after grouped hosts",
			message: notification{
				Alerts: alertList{Firing: []alert{
					{
						Labels:      map[string]string{"guest": "guest-1"},
						Annotations: map[string]string{"short": "disk queue high"},
						GeneratorURL: "https://example.test/generator",
					},
					{Labels: map[string]string{"guest": "guest-2"}},
				}},
				CommonLabels: map[string]string{"alertname": "Disk pressure"},
			},
			wantTitle: "🔴 Disk pressure · 2",
			wantText:  "guest-1 · disk queue high\nguest-2\n<https://example.test/generator|Open>",
		},
	}

	for _, test := range cases {
		t.Run(test.name, func(t *testing.T) {
			gotTitle := render(t, templates, "homelab.slack.title", test.message)
			if gotTitle != test.wantTitle {
				t.Errorf("homelab.slack.title() = %q, want %q", gotTitle, test.wantTitle)
			}

			gotText := render(t, templates, "homelab.slack.text", test.message)
			if gotText != test.wantText {
				t.Errorf("homelab.slack.text() = %q, want %q", gotText, test.wantText)
			}
			if test.wantMessage != "" && gotTitle+"\n"+gotText != test.wantMessage {
				t.Errorf("grouped Slack message = %q, want %q", gotTitle+"\n"+gotText, test.wantMessage)
			}
			lineCount := 0
			if gotText != "" {
				lineCount = strings.Count(gotText, "\n") + 1
			}
			wantLineCount := len(test.message.Alerts.Firing) + len(test.message.Alerts.Resolved)
			if strings.Contains(test.wantText, "|Open>") {
				wantLineCount++
			}
			if test.message.Alerts.Firing != nil && test.message.Alerts.Resolved != nil {
				wantLineCount++ // Recovered heading.
			}
			if lineCount != wantLineCount {
				t.Errorf("homelab.slack.text() has %d lines, want %d: %q", lineCount, wantLineCount, gotText)
			}
			if strings.Count(gotText, "|Open>") > 1 {
				t.Errorf("homelab.slack.text() has more than one link: %q", gotText)
			}
		})
	}
}

func TestHourlyDutyReportKeepsLaneOrderAndGoalLine(t *testing.T) {
	data := notification{Alerts: alertList{Firing: []alert{
		{Labels: map[string]string{"accelerator": "mac-cluster"}, Annotations: map[string]string{"summary": "mac-cluster: 50%"}},
		{Labels: map[string]string{"accelerator": "gpu-primary"}, Annotations: map[string]string{"summary": "gpu-primary: 3%"}},
	}}}
	want := "gpu-primary: 3%\nmac-cluster: 50%\n" +
		"Goal: gpu-primary, gpu-secondary, and mac-cluster each average at least 50% over 24 hours."
	if got := render(t, loadTemplates(t), "homelab.accelerator-duty-hourly.text", data); got != want {
		t.Fatalf("got %q, want %q", got, want)
	}
}
