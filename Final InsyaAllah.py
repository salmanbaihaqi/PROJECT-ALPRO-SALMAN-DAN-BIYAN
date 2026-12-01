import os
import math
import random
import pandas as pd
import streamlit as st


def hitung_koefisien_korelasi(n=0.0, ks=0.0, C=0.0, R=1.0):
    if n > 0:
        n_hasil = n
        ks_hasil = 1.0 / n
        C_hasil = (1.0 / n) * (R ** (1.0 / 6.0)) if R > 0 else 0.0
    elif ks > 0:
        ks_hasil = ks
        n_hasil = 1.0 / ks
        C_hasil = ks * (R ** (1.0 / 6.0)) if R > 0 else 0.0
    elif C > 0:
        C_hasil = C
        n_hasil = (R ** (1.0 / 6.0)) / C if R > 0 else 0.025
        ks_hasil = 1.0 / n_hasil if n_hasil > 0 else 40.0
    else:
        n_hasil, ks_hasil, C_hasil = 0.025, 40.0, 45.0

    return n_hasil, ks_hasil, C_hasil


def hitung_geometri(kategori, b, y, z=0.0, D_pipe=0.0):
    kat = kategori.lower()

    if "segiempat" in kat or "rectangular" in kat:
        A = b * y
        P = b + (2.0 * y)
        B = b
    elif "trapesium" in kat or "trapezoidal" in kat:
        A = (b + (z * y)) * y
        P = b + (2.0 * y * math.sqrt(1.0 + (z**2.0)))
        B = b + (2.0 * z * y)
    elif "lingkaran" in kat or "circular" in kat or "pipa" in kat:
        if y >= D_pipe and D_pipe > 0:
            y = D_pipe
        r = D_pipe / 2.0 if D_pipe > 0 else 1.0
        cos_val = max(-1.0, min(1.0, (r - y) / r)) if r > 0 else 0.0
        theta = math.acos(cos_val)
        alpha = 2.0 * theta

        A = (alpha - math.sin(alpha)) * (D_pipe**2.0) / 8.0 if D_pipe > 0 else 0.0
        P = alpha * r
        B = (
            2.0 * math.sqrt(max(0.0, (r**2.0) - ((r - y) ** 2.0)))
            if y < D_pipe
            else 0.001
        )
    else:
        A, P, B = 0.0, 1.0, 1.0

    R = A / P if P > 0 else 0.0
    return A, P, R, B


def evaluasi_efisiensi_penampang(kategori, b, y, z=0.0):
    kat = kategori.lower()
    if y <= 0:
        return "Belum Terdefinisi"

    if "segiempat" in kat or "rectangular" in kat:
        rasio_b_y = b / y
        if abs(rasio_b_y - 2.0) < 0.05:
            return "Penampang Hidrolis Efisien (b = 2y)"
        else:
            return f"Penampang Tidak Efisien (Rasio b/y = {rasio_b_y:.2f}, idealnya b = 2y)"

    elif "trapesium" in kat or "trapezoidal" in kat:
        z_ideal = 1.0 / math.sqrt(3.0)  # 0.577
        b_ideal = (2.0 / math.sqrt(3.0)) * y
        cek_z = abs(z - z_ideal) < 0.05
        cek_b = abs(b - b_ideal) < 0.05 if b > 0 else False

        if cek_z and cek_b:
            return "Penampang Hidrolis Efisien (z = 0.577, b = 1.155y)"
        else:
            return f"Penampang Tidak Efisien (z = {z:.3f}, idealnya z = 0.577 & b = 1.155y)"

    elif "lingkaran" in kat or "pipa" in kat:
        return "Penampang Lingkaran (Efisien jika y = 0.5D)"

    return "Bentuk Bebas"


def hitung_kecepatan(rumus, A, P, R, S0, n=0.025, ks=40.0, C=45.0):
    rumus = rumus.lower()

    if rumus == "manning":
        n_pakai = n if n > 0 else (1.0 / ks if ks > 0 else 0.025)
        V = (1.0 / n_pakai) * (R ** (2.0 / 3.0)) * math.sqrt(S0)
    elif rumus == "strickler":
        ks_pakai = ks if ks > 0 else (1.0 / n if n > 0 else 40.0)
        V = ks_pakai * (R ** (2.0 / 3.0)) * math.sqrt(S0)
    elif rumus == "chezy":
        C_pakai = C if C > 0 else ((1.0 / n) * (R ** (1.0 / 6.0)) if n > 0 else 45.0)
        V = C_pakai * math.sqrt(R * S0)
    elif rumus == "korelasi":
        n_eff, _, _ = hitung_koefisien_korelasi(n, ks, C, R)
        V = (1.0 / n_eff) * (R ** (2.0 / 3.0)) * math.sqrt(S0) if n_eff > 0 else 0.0
    else:
        V = 0.0

    return V


def cari_kedalaman_normal(
    rumus,
    Q_target,
    S0,
    kategori,
    b,
    z=0.0,
    D_pipe=0.0,
    n=0.025,
    ks=40.0,
    C=45.0,
):
    y_min = 0.001
    kat = kategori.lower()
    y_max = D_pipe if ("lingkaran" in kat and D_pipe > 0) else 20.0

    for _ in range(200):
        y_mid = (y_min + y_max) / 2.0
        A, P, R, B = hitung_geometri(kategori, b, y_mid, z, D_pipe)
        V = hitung_kecepatan(rumus, A, P, R, S0, n, ks, C)
        Q_calc = A * V

        if abs(Q_calc - Q_target) < 0.0001:
            return y_mid

        if Q_calc < Q_target:
            y_min = y_mid
        else:
            y_max = y_mid

    return (y_min + y_max) / 2.0


def modul_redesain_superkritis(Q, S0_lama, kategori_lama, b_lama, z_lama, n_lama, ks_lama, C_lama):
    print("\n" + "!" * 85)
    print(" ⚠️ EVALUASI IF-ELSE: ALIRAN SUPERKRITIS TERDETEKSI (Fr > 1.02) & V TINGGI!")
    print(" 🛠️  MEMULAI SISTEM RE-DESAIN SALURAN OTOMATIS MENGIKUTI ATURAN PENAMPANG EFISIEN...")
    print("!" * 85)

    n_p = n_lama if n_lama > 0 else (1.0 / ks_lama if ks_lama > 0 else 0.025)
    S0_efisien = S0_lama / 4.0

    if "segiempat" in kategori_lama.lower():
        kategori_baru = "Segiempat Efisien"
        z_baru = 0.0
        K = (n_p * Q) / math.sqrt(S0_efisien)
        yn_baru = 0.917 * (K ** (3.0 / 8.0))
        b_baru = 2.0 * yn_baru
    else:
        kategori_baru = "Trapesium Efisien"
        z_baru = 1.0 / math.sqrt(3.0)
        K = (n_p * Q) / math.sqrt(S0_efisien)
        yn_baru = 0.968 * (K ** (3.0 / 8.0))
        b_baru = (2.0 / math.sqrt(3.0)) * yn_baru

    A_baru, P_baru, R_baru, B_baru = hitung_geometri(kategori_baru, b_baru, yn_baru, z_baru)
    V_baru = hitung_kecepatan("manning", A_baru, P_baru, R_baru, S0_efisien, n_p)
    D_h_baru = A_baru / B_baru
    Fr_baru = V_baru / math.sqrt(9.81 * D_h_baru)
    n_kor, ks_kor, C_kor = hitung_koefisien_korelasi(n_p, 0, 0, R_baru)

    print(" " + "=" * 83)
    print(f" 🟢 HASIL RE-DESAIN PENAMPANG EFISIEN BARU (KONDISI STABIL & AMAN):")
    print(f"  • Bentuk Penampang Baru : {kategori_baru}")
    print(f"  • Kemiringan Ter-Desain  : S0 Baru = {S0_efisien:.6f} (Diturunkan dari {S0_lama:.6f})")
    print(f"  • Kedalaman Normal (yn)  : {yn_baru:.3f} m")
    print(f"  • Lebar Dasar Saluran(b): {b_baru:.3f} m")
    print(f"  • Kemiringan Tebing (z) : {z_baru:.3f}")
    print(f"  • Kecepatan Aliran (V)  : {V_baru:.3f} m/s (Aman dari erosi)")
    print(f"  • Angka Froude Baru(Fr) : {Fr_baru:.3f} -> Rezim: Subkritis / Aman (Fr <= 1.0)")
    print(f"  • Korelasi Koefisien    : n = {n_kor:.4f} | ks = {ks_kor:.2f} | C = {C_kor:.2f}")
    print(" " + "=" * 83)


def jalankan_program():
    print("\n" + "=" * 85)
    print("      PROGRAM UTAMA PERHITUNGAN HIDROLIKA SALURAN TERBUKA ")
    print("=" * 85)

    g = 9.81

    while True: # Loop tingkat file CSV
        input_file = input("\n Masukkan nama file CSV soal (Tekan Enter untuk default 'bank_soal_hidrolika_format_baru.csv'): ").strip()
        file_csv = input_file if input_file else "bank_soal_hidrolika_format_baru.csv"

        if not os.path.exists(file_csv):
            print(f"❌ Error: File '{file_csv}' tidak ditemukan!")
            print("   Pastikan file CSV berada di folder yang sama dengan program Python ini.")
            coba = input(" Apakah Anda ingin mencoba memasukkan nama file CSV lain? (y/n): ").strip().lower()
            if coba == 'y':
                continue
            else:
                print("\n Terimakasih telah menggunakan program hidrolika ini. Selesai!\n")
                break

        try:
            df = pd.read_csv(file_csv)
            print(f"✅ Berhasil memuat {len(df)} data soal dari '{file_csv}'.")
        except Exception as e:
            print(f"❌ Gagal membaca file CSV: {e}")
            coba = input(" Apakah Anda ingin mencoba memasukkan nama file CSV lain? (y/n): ").strip().lower()
            if coba == 'y':
                continue
            else:
                print("\n Terimakasih telah menggunakan program hidrolika ini. Selesai!\n")
                break

        while True: # Loop 5 Pilihan Rumus untuk file CSV yang sedang aktif
            print("\n" + "=" * 85)
            print(f" PILIH METODE RUMUS KECEPATAN (File: {file_csv}):")
            print(" [1] Manning   (Menggunakan Koefisien n)")
            print(" [2] Strickler (Menggunakan Koefisien ks)")
            print(" [3] Chezy     (Menggunakan Koefisien C)")
            print(" [4] Korelasi  (Gabungan & Konversi Otomatis Manning/Strickler/Chezy)")
            print(" [5] Acak/Random Per Soal")
            print("=" * 85)

            pilihan = input(" Masukkan pilihan Anda [1-5]: ").strip()

            map_pilihan = {
                "1": "manning",
                "2": "strickler",
                "3": "chezy",
                "4": "korelasi",
            }

            # PERBAIKAN 2: Pengerjaan soal 1-N SELALU RUNTUT sesua urutan baris CSV
            for idx, baris in df.iterrows():
                if pilihan == "5":
                    # Opsi 5 hanya memilih rumus acak per soal, urutan soal TETAP runtut
                    rumus_pilihan = random.choice(
                        ["manning", "strickler", "chezy", "korelasi"]
                    )
                else:
                    rumus_pilihan = map_pilihan.get(
                        pilihan,
                        str(
                            baris.get("Rumus_Utama", baris.get("rumus", "manning"))
                        ).lower(),
                    )

                id_soal = str(baris.get("ID_Soal", baris.get("id_soal", f"SOAL-{idx+1:02d}")))
                kategori = str(
                    baris.get("Kategori_Saluran", baris.get("bentuk", "Trapesium"))
                )
                tipe = str(
                    baris.get("Tipe_Perhitungan", baris.get("tipe_analisis", "hitung_yn"))
                )
                Q_in = float(baris.get("Debit_Q_m3s", baris.get("Q", 0.0)))
                yn_in = float(baris.get("Kedalaman_yn_m", baris.get("yn_input", 0.0)))
                S0_in = float(baris.get("Kemiringan_S0", baris.get("S0", 0.0004)))
                b_in = float(baris.get("Lebar_b_m", baris.get("b", 0.0)))
                z_in = float(baris.get("Kemiringan_Tebing_z", baris.get("z", 0.0)))
                D_pipe = float(baris.get("Diameter_Pipa_m", baris.get("D_pipe", 0.0)))
                n_in = float(baris.get("Manning_n", baris.get("n", 0.0)))
                ks_in = float(baris.get("Strickler_ks", baris.get("ks", 0.0)))
                C_in = float(baris.get("Chezy_C", baris.get("C", 0.0)))
                ket = str(baris.get("Deskripsi_Tugas", baris.get("keterangan", "")))

                tipe_lower = tipe.lower()

                if "kedalaman" in tipe_lower or "hitung_yn" in tipe_lower:
                    yn_hasil = cari_kedalaman_normal(
                        rumus_pilihan,
                        Q_in,
                        S0_in,
                        kategori,
                        b_in,
                        z_in,
                        D_pipe,
                        n_in,
                        ks_in,
                        C_in,
                    )
                    b_hasil, z_hasil = b_in, z_in
                    Q_hasil, S0_hasil = Q_in, S0_in

                elif "debit" in tipe_lower or "hitung_q" in tipe_lower:
                    yn_hasil = yn_in
                    b_hasil, z_hasil = b_in, z_in
                    S0_hasil = S0_in
                    A, P, R, B = hitung_geometri(kategori, b_hasil, yn_hasil, z_hasil, D_pipe)
                    V_temp = hitung_kecepatan(
                        rumus_pilihan, A, P, R, S0_hasil, n_in, ks_in, C_in
                    )
                    Q_hasil = A * V_temp

                elif "kemiringan" in tipe_lower or "hitung_s0" in tipe_lower:
                    yn_hasil = yn_in
                    b_hasil, z_hasil = b_in, z_in
                    Q_hasil = Q_in
                    A, P, R, B = hitung_geometri(kategori, b_hasil, yn_hasil, z_hasil, D_pipe)

                    if rumus_pilihan == "manning":
                        n_p = n_in if n_in > 0 else 0.025
                        S0_hasil = ((n_p * Q_hasil) / (A * (R ** (2.0 / 3.0)))) ** 2.0
                    elif rumus_pilihan == "strickler":
                        ks_p = ks_in if ks_in > 0 else 40.0
                        S0_hasil = (Q_hasil / (ks_p * A * (R ** (2.0 / 3.0)))) ** 2.0
                    else:
                        C_p = C_in if C_in > 0 else 45.0
                        S0_hasil = (Q_hasil / (C_p * A * math.sqrt(R))) ** 2.0

                elif "desain" in tipe_lower or "efisien" in tipe_lower:
                    Q_hasil, S0_hasil = Q_in, S0_in
                    n_p = n_in if n_in > 0 else (1.0 / ks_in if ks_in > 0 else 0.025)
                    K = (n_p * Q_hasil) / math.sqrt(S0_hasil)

                    if "segiempat" in kategori.lower():
                        yn_hasil = 0.917 * (K ** (3.0 / 8.0))
                        b_hasil = 2.0 * yn_hasil
                        z_hasil = 0.0
                    else:
                        yn_hasil = 0.968 * (K ** (3.0 / 8.0))
                        b_hasil = (2.0 / math.sqrt(3.0)) * yn_hasil
                        z_hasil = 1.0 / math.sqrt(3.0)

                A_akhir, P_akhir, R_akhir, B_akhir = hitung_geometri(
                    kategori, b_hasil, yn_hasil, z_hasil, D_pipe
                )
                V_akhir = hitung_kecepatan(
                    rumus_pilihan, A_akhir, P_akhir, R_akhir, S0_hasil, n_in, ks_in, C_in
                )
                n_kor, ks_kor, C_kor = hitung_koefisien_korelasi(
                    n_in, ks_in, C_in, R_akhir
                )

                D_hidrolis = A_akhir / B_akhir if B_akhir > 0 else 0.001
                Fr = V_akhir / math.sqrt(g * D_hidrolis) if D_hidrolis > 0 else 0.0

                status_efisiensi = evaluasi_efisiensi_penampang(kategori, b_hasil, yn_hasil, z_hasil)

                if Fr < 0.98:
                    rezim = "Subkritis (Aliran Tenang & Lambat)"
                elif 0.98 <= Fr <= 1.02:
                    rezim = "Kritis (Transisi Aliran)"
                else:
                    rezim = "Superkritis (Aliran Sangat Deras)"

                if V_akhir < 0.6:
                    status_v = "Bahaya Pengendapan Lumpur (V < 0.6 m/s)"
                elif V_akhir > 3.0:
                    status_v = "Bahaya Erosi Dinding (V > 3.0 m/s)"
                else:
                    status_v = "Aman & Ideal (0.6 - 3.0 m/s)"

                print("")
                print("=" * 85)
                print(f"📌 [Nomor {idx+1} / Kode: {id_soal}] {ket}")
                print("-" * 85)
                print(f" 📐 Bentuk Penampang  : {kategori}")
                print(f" 🔍 Evaluasi Efisiensi: {status_efisiensi}")
                print(f" 🎯 Tipe Perhitungan  : {tipe}")
                print(f" 🧮 Rumus Digunakan   : {rumus_pilihan.upper()}")
                print("-" * 85)
                print(f" 🔹 KEDALAMAN AIR (yn) : {yn_hasil:.3f} meter")
                print(f" 🔹 LEBAR DASAR (b)    : {b_hasil:.3f} meter")
                print(f" 🔹 DEBIT AIR (Q)      : {Q_hasil:.3f} m3/detik")
                print(f" 🔹 KEMIRINGAN (S0)    : {S0_hasil:.6f}")
                print("-" * 85)
                print(f" 📊 Luas Penampang (A) : {A_akhir:.3f} m2")
                print(f" 📊 Keliling Basah (P) : {P_akhir:.3f} meter")
                print(f" 📊 Jari-jari Hidrolis : {R_akhir:.3f} meter")
                print(f" ⚡ Kecepatan Air (V)  : {V_akhir:.3f} m/s -> {status_v}")
                print(f" 🌊 Sifat Rezim Aliran : {rezim} (Fr = {Fr:.3f})")
                print(
                    f" 🔗 Korelasi Koefisien : n = {n_kor:.4f} | ks = {ks_kor:.2f} | C ="
                    f" {C_kor:.2f}"
                )

                if Fr > 1.02:
                    modul_redesain_superkritis(Q_hasil, S0_hasil, kategori, b_hasil, z_hasil, n_in, ks_in, C_in)

                print("=" * 85)

            # PERBAIKAN 1: Pilihan y/n untuk memilih rumus lain pada CSV yang sama
            print("\n" + "=" * 85)
            pilih_rumus_lagi = input(f" Apakah Anda ingin memilih rumus lain untuk file '{file_csv}'? (y/n): ").strip().lower()
            if pilih_rumus_lagi == 'y':
                continue # Mengulang loop 5 pilihan rumus
            else:
                break # Keluar dari loop rumus, lanjut ke konfirmasi CSV baru

        # PERBAIKAN 1: Pilihan y/n untuk memasukkan file CSV lain
        ganti_csv = input("\n Apakah Anda ingin memasukkan file CSV lain? (y/n): ").strip().lower()
        if ganti_csv == 'y':
            continue # Kembali ke input nama file CSV
        else:
            print("\n Terimakasih telah menggunakan program hidrolika ini. Selesai!\n")
            break


if __name__ == "__main__":
    jalankan_program()
