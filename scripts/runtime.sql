-- Ejecutar una sola vez con psql como operador de una instalación nueva.
\set ON_ERROR_STOP on
CREATE ROLE safinah_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOINHERIT NOREPLICATION NOBYPASSRLS;
\password safinah_runtime
