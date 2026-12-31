package nakama

import (
	"crypto/tls"
	"errors"
	"fmt"
	"mime"
	"net"
	"net/smtp"
	"strconv"
	"strings"
	"time"
)

// SMTP es el servidor de correo con el que se envían los códigos de recuperación (opcional).
type SMTP struct {
	Host    string
	Puerto  int
	Usuario string
	Clave   string
	De      string
}

// Lista indica si está configurado.
func (s SMTP) Lista() bool { return s.Host != "" && s.De != "" }

func local(h string) bool {
	ip := net.ParseIP(h)
	return h == "localhost" || ip != nil && ip.IsLoopback()
}

// Envia manda un correo de texto. Exige cifrado salvo que el servidor de correo esté en la misma máquina.
func (s SMTP) Envia(a, asunto, texto string) error {
	limpio := func(x string) string { return strings.NewReplacer("\r", "", "\n", "").Replace(x) }
	a = limpio(a)
	dir := net.JoinHostPort(s.Host, strconv.Itoa(s.Puerto))
	con, err := net.DialTimeout("tcp", dir, 10*time.Second)
	if err != nil {
		return err
	}
	defer con.Close()
	_ = con.SetDeadline(time.Now().Add(30 * time.Second))
	tc := &tls.Config{ServerName: s.Host, MinVersion: tls.VersionTLS12}
	cifrado := s.Puerto == 465
	if cifrado {
		con = tls.Client(con, tc)
	}
	c, err := smtp.NewClient(con, s.Host)
	if err != nil {
		return err
	}
	defer c.Close()
	if !cifrado {
		if ok, _ := c.Extension("STARTTLS"); ok {
			if err = c.StartTLS(tc); err != nil {
				return err
			}
		} else if !local(s.Host) {
			return errors.New("el servidor de correo no admite cifrado")
		}
	}
	if s.Usuario != "" {
		if err = c.Auth(smtp.PlainAuth("", s.Usuario, s.Clave, s.Host)); err != nil {
			return err
		}
	}
	de := s.De
	if i := strings.LastIndex(de, "<"); i >= 0 {
		de = strings.TrimSuffix(de[i+1:], ">")
	}
	if err = c.Mail(de); err != nil {
		return err
	}
	if err = c.Rcpt(a); err != nil {
		return err
	}
	w, err := c.Data()
	if err != nil {
		return err
	}
	if _, err = fmt.Fprintf(w, "From: %s\r\nTo: %s\r\nSubject: %s\r\nDate: %s\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n%s",
		limpio(s.De), a, mime.QEncoding.Encode("utf-8", limpio(asunto)), time.Now().Format(time.RFC1123Z), texto); err != nil {
		return err
	}
	if err = w.Close(); err != nil {
		return err
	}
	return c.Quit()
}
