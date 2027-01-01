CREATE DATABASE IF NOT EXISTS ekspor_indonesia CHARACTER SET utf8mb4;
USE ekspor_indonesia;

CREATE TABLE `data_lengkap` (
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `year` bigint(20) DEFAULT NULL,
  `trade_flow` text DEFAULT NULL,
  `trade_value` double DEFAULT NULL,
  `produk_label` text DEFAULT NULL,
  `status` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `evaluasi_cluster` (
  `redam` double DEFAULT NULL,
  `skala` text DEFAULT NULL,
  `algoritma` text DEFAULT NULL,
  `k` bigint(20) DEFAULT NULL,
  `silhouette` double DEFAULT NULL,
  `davies_bouldin` double DEFAULT NULL,
  `stabilitas` double DEFAULT NULL,
  `kelompok_terkecil` bigint(20) DEFAULT NULL,
  `inertia` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `hasil_cluster` (
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `produk_label` text DEFAULT NULL,
  `nilai_ekspor` double DEFAULT NULL,
  `pertumbuhan` double DEFAULT NULL,
  `volatilitas` double DEFAULT NULL,
  `porsi_tahun_naik` double DEFAULT NULL,
  `kelengkapan` double DEFAULT NULL,
  `cluster` bigint(20) DEFAULT NULL,
  `nama_cluster` text DEFAULT NULL,
  `peringkat` double DEFAULT NULL,
  `skor` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `indikator` (
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `produk_label` text DEFAULT NULL,
  `nilai_ekspor` double DEFAULT NULL,
  `pertumbuhan` double DEFAULT NULL,
  `volatilitas` double DEFAULT NULL,
  `porsi_tahun_naik` double DEFAULT NULL,
  `kelengkapan` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `log_akuisisi` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `waktu` datetime NOT NULL,
  `negara` varchar(100) NOT NULL,
  `tahun` smallint(6) NOT NULL,
  `produk` text NOT NULL,
  `status` varchar(10) NOT NULL,
  `percobaan` int(11) NOT NULL,
  `jumlah_baris` int(11) NOT NULL,
  `pesan` text DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `perdagangan` (
  `reporter` varchar(100) NOT NULL,
  `partner` varchar(100) NOT NULL,
  `hs_code` char(4) NOT NULL,
  `produk_label` text DEFAULT NULL,
  `year` smallint(6) NOT NULL,
  `trade_flow` varchar(20) NOT NULL,
  `trade_value` double DEFAULT NULL,
  `source` varchar(50) NOT NULL,
  `retrieved_at` datetime NOT NULL,
  PRIMARY KEY (`reporter`,`partner`,`hs_code`,`year`,`trade_flow`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `rekomendasi` (
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `peringkat_awal` bigint(20) DEFAULT NULL,
  `tahan_tanpa_tahun_akhir` tinyint(1) DEFAULT NULL,
  `tahan_hapus_indikator` bigint(20) DEFAULT NULL,
  `tahan_naik_100_persen` double DEFAULT NULL,
  `keyakinan` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `skor_potensi` (
  `peringkat` bigint(20) DEFAULT NULL,
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `produk_label` text DEFAULT NULL,
  `nilai_ekspor` double DEFAULT NULL,
  `pertumbuhan` double DEFAULT NULL,
  `volatilitas` double DEFAULT NULL,
  `porsi_tahun_naik` double DEFAULT NULL,
  `kelengkapan` double DEFAULT NULL,
  `nilai_terakhir` double DEFAULT NULL,
  `alasan_gugur` text DEFAULT NULL,
  `s_nilai` double DEFAULT NULL,
  `s_pertumbuhan` double DEFAULT NULL,
  `s_konsistensi` double DEFAULT NULL,
  `s_kelengkapan` double DEFAULT NULL,
  `skor` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `tuning_cluster` (
  `redam` double DEFAULT NULL,
  `skala` text DEFAULT NULL,
  `algoritma` text DEFAULT NULL,
  `k` bigint(20) DEFAULT NULL,
  `silhouette` double DEFAULT NULL,
  `davies_bouldin` double DEFAULT NULL,
  `stabilitas` double DEFAULT NULL,
  `kelompok_terkecil` bigint(20) DEFAULT NULL,
  `inertia` double DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `uji_alasan` (
  `skenario` text DEFAULT NULL,
  `status` text DEFAULT NULL,
  `partner` text DEFAULT NULL,
  `hs_code` text DEFAULT NULL,
  `alasan` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `uji_naik` (
  `percobaan` bigint(20) DEFAULT NULL,
  `berubah` bigint(20) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `uji_skenario` (
  `skenario` text DEFAULT NULL,
  `tetap` text DEFAULT NULL,
  `korelasi_peringkat` double DEFAULT NULL,
  `keluar` text DEFAULT NULL,
  `masuk` text DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
